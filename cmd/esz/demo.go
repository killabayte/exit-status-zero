package main

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"strings"
)

const before = `echo $(( $1 / $2 ))`
const wrong = `echo $(( $1 / $2 + 1 ))`
const fixed = `echo $(( ($1 + $2 - 1) / $2 ))`
const tests = `set -eu
test "$(sh pages.sh 21 10)" = 3
test "$(sh pages.sh 20 10)" = 2
test "$(sh pages.sh 0 10)" = 0
echo "3 pagination examples passed"
`

// This adapter exercises the production transport against a deterministic task.
func fixture() error {
	var q Request
	if err := json.NewDecoder(os.Stdin).Decode(&q); err != nil {
		return err
	}
	if q.Protocol != 1 || q.Issue != "SHOP-42" {
		return errTransition
	}
	head, _ := json.Marshal(q.Head)
	cents := 4
	reply := Reply{ID: q.ID, Head: head, Stage: q.Stage, Base: q.Base, Attempt: q.Attempt, Cents: &cents}
	switch q.Stage {
	case "implement":
		cents = 12
		next := wrong
		if q.Attempt == 2 {
			if q.Feedback["review"] == nil {
				return errors.New("missing prior findings")
			}
			next = fixed
		}
		reply.Patch = "diff --git a/pages.sh b/pages.sh\n--- a/pages.sh\n+++ b/pages.sh\n@@ -1 +1 @@\n-" + before + "\n+" + next + "\n"
	case "review":
		if q.Diff == nil {
			return errTransition
		}
		reply.Review = Review{Verdict: "changes", Summary: "Full pages are overcounted.", Findings: []Finding{{Severity: "major", Message: "20 items at size 10 must yield 2 pages."}}}
		if strings.Contains(*q.Diff, "+"+fixed) {
			reply.Review = Review{Verdict: "pass", Summary: "Rounding up preserves exact multiples.", Findings: []Finding{}}
		}
	default:
		return errTransition
	}
	return output(reply)
}

func demo(ctx context.Context) error {
	if err := os.MkdirAll(".agent-runs", 0700); err != nil {
		return err
	}
	root, err := os.MkdirTemp(".agent-runs", "go-demo-")
	if err != nil {
		return err
	}
	root, err = filepath.Abs(root)
	if err != nil {
		return err
	}
	db := filepath.Join(root, "demo.sqlite")
	s, err := openStore(db, "")
	if err != nil {
		return err
	}
	defer s.db.Close()
	repo := filepath.Join(root, "sample")
	if err = os.Mkdir(repo, 0700); err != nil {
		return err
	}
	for path, data := range map[string]string{"pages.sh": before + "\n", "test.sh": tests} {
		if err = os.WriteFile(filepath.Join(repo, path), []byte(data), 0600); err != nil {
			return err
		}
	}
	for _, args := range [][]string{{"init", "-q", "-b", "main"}, {"add", "--", "pages.sh", "test.sh"}, {"-c", "user.name=ESZ demo", "-c", "user.email=demo@localhost", "commit", "-qm", "Reproduce pagination bug"}} {
		if _, err = git(repo, args...); err != nil {
			return err
		}
	}
	task := Task{Issue: "SHOP-42", Title: "Count the last partial page", Criteria: []string{
		"21 items at size 10 produce 3 pages", "20 items produce 2 pages", "An empty result produces 0 pages"},
		Budget: 50, Check: []string{"sh", "test.sh"}}
	r, err := plan(ctx, s, repo, "HEAD", task)
	if err != nil {
		return err
	}
	executable, err := os.Executable()
	if err != nil {
		return err
	}
	for n := 1; n <= 2; n++ {
		for _, claim := range []Action{{Stage: "implement", Actor: "fixture-builder", Cost: 15}, {Stage: "review", Actor: "fixture-reviewer", Cost: 5}} {
			r, err = execute(ctx, s, r.ID, n, claim, []string{executable, "demo-adapter"})
			if err != nil {
				return err
			}
		}
		if n == 1 {
			if r.Phase != "blocked" || r.Review == nil {
				return errors.New("expected blocked attempt")
			}
			r, err = s.Apply(ctx, r.ID, 1, Action{Kind: "retry", Reason: "Handle exact multiples"})
			if err != nil {
				return err
			}
		}
	}
	if r.Phase != "verify" {
		return errors.New("expected a fresh review")
	}
	if _, err = s.Apply(ctx, r.ID, 1, Action{Kind: "approve", Head: r.Head, Actor: "old-fixture"}); !errors.Is(err, errStale) {
		return errors.New("stale evidence failure")
	}
	r, err = execute(ctx, s, r.ID, 2, Action{Stage: "check", Actor: "local-ci", Head: r.Head}, nil)
	if err != nil {
		return err
	}
	if r.Phase != "ready" {
		return errors.New("pagination tests failed")
	}
	r, err = s.Apply(ctx, r.ID, 2, Action{Kind: "approve", Head: r.Head, Actor: "demo-simulated-human"})
	if err != nil {
		return err
	}
	target := filepath.Join(root, "delivery")
	bundle, err := deliver(ctx, s, r, 2, r.Head, target)
	if err != nil {
		return err
	}
	history, err := s.History(ctx, r.ID)
	if err != nil {
		return err
	}
	phases := []string{}
	for _, event := range history {
		if event.Kind == "claim" {
			continue
		}
		name := event.Run.Phase
		if event.Kind == "stale" {
			name = "stale ignored"
		}
		phases = append(phases, name)
	}
	return output(map[string]any{"mode": "Offline demo with simulated workers, costs and approval", "id": r.ID, "database": db,
		"repo": repo, "branch": r.branch(), "phases": phases,
		"delivery": target, "manifest": bundle})
}
