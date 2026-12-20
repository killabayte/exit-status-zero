package main

import (
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func sampleTask() Task {
	return Task{Issue: "T-1", Title: "Fix pagination", Criteria: []string{"Pass the examples"}, Budget: 50, Check: []string{"true"}}
}

var baseSHA = strings.Repeat("a", 40)
var testSHA = strings.Repeat("b", 40)
var submit = Action{Kind: "submit", Actor: "builder", Head: testSHA, Cost: 2}

func review(severity string) Action {
	v := &Review{Actor: "qa", Verdict: "pass", Summary: "reviewed", Findings: []Finding{}}
	if severity != "" {
		v.Findings = append(v.Findings, Finding{Severity: severity, Message: "Check calculation"})
	}
	return Action{Kind: "review", Head: testSHA, Review: v, Actor: v.Actor, Cost: 1}
}
func testStore(t *testing.T, file, dsn string) *Store {
	t.Helper()
	s, err := openStore(file, dsn)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { s.db.Close() })
	return s
}
func create(t *testing.T, s *Store) Run {
	t.Helper()
	r, err := s.Create(t.Context(), sampleTask(), ".", baseSHA)
	if err != nil {
		t.Fatal(err)
	}
	return r
}
func step(t *testing.T, s *Store, r Run, a Action) Run {
	t.Helper()
	next, err := s.Apply(t.Context(), r.ID, r.Attempt, a)
	if err != nil {
		t.Fatalf("%s: %v", a.Kind, err)
	}
	return next
}

func TestStoreContract(t *testing.T) {
	for _, backend := range []string{"sqlite", "postgres"} {
		t.Run(backend, func(t *testing.T) {
			dsn := ""
			if backend == "postgres" {
				dsn = os.Getenv("ESZ_TEST_DATABASE_URL")
				if dsn == "" {
					t.Skip("use a disposable ESZ_TEST_DATABASE_URL for PostgreSQL")
				}
			}
			file := filepath.Join(t.TempDir(), "state.db")
			a, b := testStore(t, file, dsn), testStore(t, file, dsn)
			ctx := t.Context()
			r := create(t, a)
			start := make(chan struct{})
			done := make(chan error, 2)
			for _, s := range []*Store{a, b} {
				go func() {
					<-start
					_, err := s.Apply(ctx, r.ID, 1, Action{Kind: "claim", Stage: "implement", Actor: "builder", Cost: 5})
					done <- err
				}()
			}
			close(start)
			first, second := <-done, <-done
			if (first == nil) == (second == nil) {
				t.Fatalf("claim results %v %v", first, second)
			}
			r, err := a.Get(ctx, r.ID)
			if err != nil || r.Held != 5 || r.Worker == nil {
				t.Fatalf("claim: %+v %v", r, err)
			}
			action := submit
			action.Key = r.Worker.Key
			r = step(t, b, r, action)
			if _, err = a.Apply(ctx, r.ID, 1, action); !errors.Is(err, errStale) {
				t.Fatal("duplicate response", err)
			}
			r = step(t, a, r, review("major"))
			if r.Phase != "blocked" || r.Held != 0 || r.Spent != 3 {
				t.Fatal(r)
			}
			r = step(t, b, r, Action{Kind: "retry", Reason: "correct it"})
			r = step(t, b, r, submit)
			for _, bad := range []Action{
				{Kind: "approve", Head: testSHA, Actor: "op"},
				{Kind: "verify", Head: testSHA, Actor: "check", CI: &Result{}},
				{Kind: "review", Actor: "builder", Review: &Review{Actor: "builder", Summary: "self", Verdict: "pass", Findings: []Finding{}}, Head: testSHA},
				{Kind: "claim", Stage: "review", Actor: "qa", Cost: 46},
			} {
				if _, err = a.Apply(ctx, r.ID, 2, bad); err == nil {
					t.Fatalf("accepted %v", bad)
				}
			}
			if _, err = a.Apply(ctx, r.ID, 1, review("")); !errors.Is(err, errStale) {
				t.Fatal("old result", err)
			}
			r = step(t, a, r, review("minor"))
			r = step(t, b, r, Action{Kind: "claim", Stage: "check", Actor: "ci", Head: testSHA})
			r = step(t, a, r, Action{Kind: "verify", Key: r.Worker.Key, Actor: "ci", Head: testSHA, CI: &Result{Exit: 0}})
			for _, bad := range []Action{{Kind: "approve", Actor: "QA", Head: testSHA}, {Kind: "approve", Actor: "op", Head: baseSHA}} {
				if _, err = a.Apply(ctx, r.ID, 2, bad); err == nil {
					t.Fatal("wrong approval")
				}
			}
			r = step(t, b, r, Action{Kind: "approve", Actor: "op", Head: testSHA})
			if !r.approved(2, testSHA) || r.Spent != 6 {
				t.Fatal(r)
			}
			history, err := a.History(ctx, r.ID)
			if err != nil || len(history) != r.Version || history[len(history)-1].Kind != "approve" {
				t.Fatal("missing history", err)
			}
			r = step(t, b, r, Action{Kind: "retry", Reason: "repeat"})
			if r.Head != "" || r.CI != nil || r.Approval != "" || r.Review != nil || r.Spent != 6 {
				t.Fatal("inherited evidence", r)
			}
			if _, err = a.List(ctx); err != nil {
				t.Fatal(err)
			}
		})
	}
}

func TestOverrunAndHolds(t *testing.T) {
	s := testStore(t, filepath.Join(t.TempDir(), "s.db"), "")
	r := create(t, s)
	claim := Action{Kind: "claim", Stage: "implement", Actor: "builder", Cost: 1}
	r = step(t, s, r, claim)
	a := submit
	a.Key = r.Worker.Key
	r = step(t, s, r, a)
	if r.Spent != 2 || r.Phase != "blocked" || r.Head != "" {
		t.Fatal(r)
	}
	r = step(t, s, r, Action{Kind: "retry", Reason: "next"})
	r = step(t, s, r, claim)
	r = step(t, s, r, Action{Kind: "failure", Key: r.Worker.Key})
	if r.Phase != "blocked" || r.Held != 1 || r.Worker != nil {
		t.Fatal(r)
	}
}
