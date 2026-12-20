package main

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestCancelStopsProcessGroup(t *testing.T) {
	for _, op := range []string{"cancel", "retry"} {
		t.Run(op, func(t *testing.T) {
			dir := t.TempDir()
			db := filepath.Join(dir, "runs.db")
			a, b := testStore(t, db, ""), testStore(t, db, "")
			ctx, stop := context.WithTimeout(t.Context(), 8*time.Second)
			defer stop()
			r, err := a.Create(ctx, sampleTask(), dir, baseSHA)
			if err != nil {
				t.Fatal(err)
			}
			done := make(chan error, 1)
			script := `echo active > started
     (sleep 1; echo leaked > continued) &
     wait`
			go func() {
				_, err := execute(ctx, a, r.ID, 1, Action{Stage: "implement", Actor: "build", Cost: 10}, []string{"sh", "-c", script})
				done <- err
			}()
			marker := filepath.Join(dir, "started")
			for {
				if _, err := os.Stat(marker); err == nil {
					break
				}
				select {
				case <-ctx.Done():
					t.Fatal("worker never started")
				case <-time.After(10 * time.Millisecond):
				}
			}
			step(t, b, r, Action{Kind: op, Reason: "operator decision"})
			if err := <-done; !errors.Is(err, errStale) {
				t.Fatalf("expected superseded worker, got %v", err)
			}
			time.Sleep(1100 * time.Millisecond)
			if _, err = os.Stat(filepath.Join(dir, "continued")); !os.IsNotExist(err) {
				t.Fatal("descendant kept running")
			}
			updated, err := b.Get(ctx, r.ID)
			if err != nil || updated.Worker != nil || updated.Held != 10 || updated.Spent != 0 || updated.Head != "" {
				t.Fatal(updated, err)
			}
			history, err := a.History(ctx, r.ID)
			if err != nil || history[len(history)-1].Kind != "stale" {
				t.Fatal(history, err)
			}
		})
	}
}

func setupRepo(t *testing.T, cmd string) (*Store, Run) {
	t.Helper()
	dir := t.TempDir()
	s := testStore(t, filepath.Join(t.TempDir(), "state.db"), "")
	if err := os.WriteFile(filepath.Join(dir, "pages.sh"), []byte(before+"\n"), 0600); err != nil {
		t.Fatal(err)
	}
	for _, args := range [][]string{{"init", "-q", "-b", "main"}, {"add", "pages.sh"}, {"-c", "user.name=test", "-c", "user.email=test@localhost", "commit", "-qm", "start"}} {
		if _, err := git(dir, args...); err != nil {
			t.Fatal(err)
		}
	}
	task := sampleTask()
	task.Check = []string{"sh", "-c", cmd}
	r, err := plan(t.Context(), s, dir, "HEAD", task)
	if err != nil {
		t.Fatal(err)
	}
	if err = checkCandidate(r, r.Base); err == nil {
		t.Fatal("accepted unchanged SHA")
	}
	sha, err := patchCommit(r, "diff --git a/pages.sh b/pages.sh\n--- a/pages.sh\n+++ b/pages.sh\n@@ -1 +1 @@\n-"+before+"\n+"+fixed+"\n")
	if err != nil {
		t.Fatal(err)
	}
	v, err := command(t.Context(), s, []string{"submit", r.ID, "1", sha, "builder", "1"})
	if err != nil {
		t.Fatal(err)
	}
	r = v.(Run)
	if data, err := os.ReadFile(filepath.Join(dir, "pages.sh")); err != nil || string(data) != before+"\n" {
		t.Fatal("operator checkout changed")
	}
	return s, step(t, s, r, Action{Kind: "review", Actor: "qa", Head: sha, Review: review("").Review})
}
func TestDetachedVerification(t *testing.T) {
	t.Setenv("ESZ_DATABASE_URL", "do-not-inherit")
	for _, tt := range []struct {
		name, cmd string
		want      int
	}{
		{"clean", `test -z "$ESZ_DATABASE_URL" && test "$(sh pages.sh 21 10)" = 3`, 0},
		{"failed", "exit 17", 17}, {"tracked mutation", "echo changed > pages.sh", 125},
	} {
		t.Run(tt.name, func(t *testing.T) {
			s, r := setupRepo(t, tt.cmd)
			ctx := t.Context()
			r, err := execute(ctx, s, r.ID, 1, Action{Stage: "check", Actor: "local-ci", Head: r.Head}, nil)
			if err != nil || r.CI == nil || r.CI.Exit != tt.want {
				t.Fatal(r, err)
			}
			list, err := git(r.Repo, "worktree", "list", "--porcelain")
			if err != nil || strings.Count(list, "worktree ") != 1 {
				t.Fatal("worktree leaked", err)
			}
			dest := filepath.Join(t.TempDir(), "delivery")
			if _, err = deliver(ctx, s, r, 1, r.Head, dest); err == nil {
				t.Fatal("early export")
			}
			if tt.want != 0 {
				if r.Phase != "blocked" {
					t.Fatal(r)
				}
				return
			}
			r = step(t, s, r, Action{Kind: "approve", Head: r.Head, Actor: "operator"})
			manifest, err := deliver(ctx, s, r, 1, r.Head, dest)
			if err != nil {
				t.Fatal(err)
			}
			data, err := os.ReadFile(filepath.Join(dest, "source.tar"))
			if err != nil || fmt.Sprintf("%x", sha256.Sum256(data)) != manifest["sha256"] {
				t.Fatal("archive mismatch")
			}
			if _, err = deliver(ctx, s, r, 1, r.Head, dest); err == nil {
				t.Fatal("overwritten output")
			}
			step(t, s, r, Action{Kind: "retry", Reason: "try again"})
			if _, err = deliver(ctx, s, r, 1, r.Head, dest+"-late"); !errors.Is(err, errStale) {
				t.Fatal("stale export", err)
			}
		})
	}
}
func TestReadOnlyAPI(t *testing.T) {
	s := testStore(t, filepath.Join(t.TempDir(), "s.db"), "")
	r := create(t, s)
	r = step(t, s, r, Action{Kind: "claim", Stage: "implement", Actor: "worker", Cost: 10})
	api := routes(s, nil)
	for _, tc := range []struct {
		method, path string
		code         int
	}{
		{"GET", "/healthz", 204}, {"GET", "/v1/runs", 200}, {"GET", "/v1/runs/" + r.ID + "/events", 200},
		{"GET", "/v1/runs/unknown/events", 404}, {"POST", "/v1/runs", 405},
	} {
		rec := httptest.NewRecorder()
		api.ServeHTTP(rec, httptest.NewRequest(tc.method, "http://127.0.0.1:8787"+tc.path, nil))
		if rec.Code != tc.code {
			t.Fatal(rec.Code, tc)
		}
		if rec.Code == 200 {
			if strings.Contains(rec.Body.String(), r.Worker.Key) || strings.Contains(rec.Body.String(), `"check"`) || !json.Valid(rec.Body.Bytes()) {
				t.Fatal("invalid projection", rec.Body)
			}
		}
	}
}
func TestMalformedAdapter(t *testing.T) {
	s := testStore(t, filepath.Join(t.TempDir(), "s.db"), "")
	r := create(t, s)
	next, err := execute(t.Context(), s, r.ID, 1, Action{Stage: "implement", Actor: "a", Cost: 10}, []string{"sh", "-c", "echo '{}'"})
	if err == nil || next.Phase != "blocked" || next.Held != 10 {
		t.Fatal(next, err)
	}
}
