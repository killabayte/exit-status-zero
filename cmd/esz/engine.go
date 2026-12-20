package main

import (
	"crypto/rand"
	"errors"
	"fmt"
	"regexp"
	"strings"
	"unicode"
)

type Task struct {
	Issue    string   `json:"issue"`
	Title    string   `json:"title"`
	Criteria []string `json:"criteria"`
	Budget   int      `json:"budgetCents"`
	Check    []string `json:"check"`
}
type Finding struct {
	Severity string `json:"severity"`
	Message  string `json:"message"`
}
type Review struct {
	Actor    string    `json:"actor"`
	Verdict  string    `json:"verdict"`
	Summary  string    `json:"summary"`
	Findings []Finding `json:"findings"`
}
type Claim struct {
	Key   string `json:"key"`
	Stage string `json:"stage"`
	Actor string `json:"actor"`
	Cap   int    `json:"cap"`
}
type Result struct {
	Exit   int    `json:"exit"`
	Output string `json:"output"`
}
type Run struct {
	Task
	ID       string  `json:"id"`
	Repo     string  `json:"repo"`
	Base     string  `json:"base"`
	Head     string  `json:"head,omitempty"`
	Author   string  `json:"author,omitempty"`
	Approval string  `json:"approval,omitempty"`
	Attempt  int     `json:"attempt"`
	Version  int     `json:"version"`
	Phase    string  `json:"phase"`
	Reason   string  `json:"reason,omitempty"`
	Review   *Review `json:"review,omitempty"`
	CI       *Result `json:"ci,omitempty"`
	Worker   *Claim  `json:"worker,omitempty"`
	Spent    int     `json:"spent"`
	Held     int     `json:"held"`
	Updated  string  `json:"updated"`
}

// Actions are constructed by the CLI and the runner, never decoded from an adapter.
type Action struct {
	Kind, Key, Stage, Actor, Head, Reason string
	Cost                                  int
	Review                                *Review
	CI                                    *Result
}

var shaRE = regexp.MustCompile("^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
var errStale = errors.New("stale attempt or worker, completion ignored")
var errTransition = errors.New("invalid transition, actor or revision")
var errBudget = errors.New("invalid cost or insufficient budget")

func token() string {
	var b [16]byte
	rand.Read(b[:])
	b[6] = (b[6] & 0x0f) | 0x40
	b[8] = (b[8] & 0x3f) | 0x80
	return fmt.Sprintf("%x-%x-%x-%x-%x", b[:4], b[4:6], b[6:8], b[8:10], b[10:])
}
func valid(s string, n int) bool {
	return len(s) <= n && strings.TrimSpace(s) != "" && strings.IndexFunc(s, unicode.IsControl) < 0
}
func validMoney(n int) bool { return n >= 0 && n <= 100_000_000 }
func actor(s string) string { return strings.ToLower(strings.TrimSpace(s)) }
func (t Task) validate() error {
	if !valid(t.Title, 180) || !valid(t.Issue, 140) || len(t.Criteria) < 1 || len(t.Criteria) > 20 || len(t.Check) < 1 || len(t.Check) > 64 || !validMoney(t.Budget) {
		return errors.New("invalid task, require issue, title, criteria, budgetCents and check argv")
	}
	for _, c := range t.Criteria {
		if !valid(c, 500) {
			return errors.New("invalid criterion")
		}
	}
	for _, arg := range t.Check {
		if !valid(arg, 2048) {
			return errors.New("invalid check argument")
		}
	}
	return nil
}

func (r *Run) block(reason string) { r.Phase = "blocked"; r.Reason = reason }
func (r Run) branch() string       { return fmt.Sprintf("esz/%s-%d", r.ID, r.Attempt) }
func (r Run) approved(n int, head string) bool {
	return r.Phase == "approved" && r.Attempt == n && r.Head == head && r.Approval != "" && r.CI != nil && r.CI.Exit == 0
}
func (r *Run) settle(a Action) error {
	if !validMoney(a.Cost) {
		return errBudget
	}
	if w := r.Worker; w != nil {
		if w.Actor != actor(a.Actor) {
			return errTransition
		}
		r.Held -= w.Cap
		r.Worker = nil
		if a.Cost > w.Cap {
			r.Spent += a.Cost
			r.block("worker exceeded reservation")
			return nil
		}
	}
	if a.Cost > r.Budget-r.Spent-r.Held {
		return errBudget
	}
	r.Spent += a.Cost
	return nil
}

// Mutate a private copy. The store commits it only when this function succeeds.
func (r *Run) advance(a Action) error {
	if r.Phase == "cancelled" {
		return errTransition
	}
	who := actor(a.Actor)
	if a.Kind == "cancel" || a.Kind == "retry" {
		if !valid(a.Reason, 500) {
			return errors.New("reason required")
		}
		if a.Kind == "cancel" {
			if r.Phase == "approved" {
				return errTransition
			}
			r.Phase = "cancelled"
			r.Worker = nil
			r.Reason = a.Reason
		} else {
			*r = Run{Task: r.Task, ID: r.ID, Repo: r.Repo, Base: r.Base, Version: r.Version,
				Phase: "planned", Attempt: r.Attempt + 1, Spent: r.Spent, Held: r.Held}
		}
		return nil
	}
	if r.Worker != nil && (a.Key == "" || r.Worker.Key != a.Key) {
		return errors.New("worker owns this attempt")
	}
	if a.Key != "" && (r.Worker == nil || r.Worker.Key != a.Key) {
		return errStale
	}
	if a.Kind == "failure" {
		if r.Worker == nil {
			return errTransition
		}
		r.Worker = nil
		r.block("worker failed, check local diagnostic and outstanding reservation")
		return nil
	}
	if !valid(who, 80) {
		return errors.New("actor required")
	}
	switch a.Kind {
	case "claim":
		if r.Worker != nil {
			return errTransition
		}
		switch a.Stage {
		case "implement":
			if r.Phase != "planned" {
				return errTransition
			}
		case "review":
			if r.Phase != "review" || who == r.Author {
				return errTransition
			}
		case "check":
			if r.Phase != "verify" || a.Head != r.Head || a.Cost != 0 {
				return errTransition
			}
		default:
			return errTransition
		}
		if !validMoney(a.Cost) || a.Cost > r.Budget-r.Spent-r.Held {
			return errBudget
		}
		r.Worker = &Claim{Key: token(), Stage: a.Stage, Actor: who, Cap: a.Cost}
		r.Held += a.Cost
	case "submit":
		if r.Phase != "planned" || !shaRE.MatchString(a.Head) || a.Head == r.Base {
			return errTransition
		}
		if err := r.settle(a); err != nil || r.Phase == "blocked" {
			return err
		}
		r.Author = who
		r.Head = a.Head
		r.Phase = "review"
	case "review":
		v := a.Review
		if r.Phase != "review" || r.Head != a.Head || who == r.Author || v == nil || actor(v.Actor) != who {
			return errTransition
		}
		if (v.Verdict != "pass" && v.Verdict != "changes") || !valid(v.Summary, 1000) || v.Findings == nil || len(v.Findings) > 50 {
			return errors.New("invalid review")
		}
		blocked := v.Verdict == "changes"
		for _, f := range v.Findings {
			if !valid(f.Message, 1000) {
				return errors.New("invalid finding")
			}
			switch f.Severity {
			case "minor":
			case "major", "critical":
				blocked = true
			default:
				return errors.New("invalid severity")
			}
		}
		if err := r.settle(a); err != nil || r.Phase == "blocked" {
			return err
		}
		copyReview := *v
		copyReview.Actor = who
		r.Review = &copyReview
		r.Phase = "verify"
		if blocked {
			r.block("review requires changes")
		}
	case "verify":
		if r.Phase != "verify" || a.Head != r.Head || a.CI == nil || r.Worker == nil || r.Worker.Stage != "check" {
			return errTransition
		}
		r.Worker = nil
		r.CI = a.CI
		r.Phase = "ready"
		if a.CI.Exit != 0 {
			r.block("check failed")
		}
	case "approve":
		if r.Phase != "ready" || r.Head != a.Head || r.Review == nil || r.CI == nil || r.CI.Exit != 0 || who == r.Author || who == r.Review.Actor {
			return errTransition
		}
		r.Approval = who
		r.Phase = "approved"
	default:
		return errTransition
	}
	return nil
}
