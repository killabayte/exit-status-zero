package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"
)

// Consume the full stream without allocating unbounded memory.
type limited struct {
	buf      bytes.Buffer
	max      int
	overflow bool
}

func (b *limited) Write(p []byte) (int, error) {
	n := len(p)
	if n > b.max-b.buf.Len() {
		p = p[:b.max-b.buf.Len()]
		b.overflow = true
	}
	_, err := b.buf.Write(p)
	return n, err
}

type Request struct {
	Protocol int            `json:"protocol"`
	ID       string         `json:"id"`
	Attempt  int            `json:"attempt"`
	Stage    string         `json:"stage"`
	Issue    string         `json:"issue"`
	Title    string         `json:"title"`
	Criteria []string       `json:"criteria"`
	Base     string         `json:"base"`
	Head     *string        `json:"head"`
	Cap      int            `json:"maxCents"`
	Diff     *string        `json:"diff"`
	Feedback map[string]any `json:"feedback"`
}
type Reply struct {
	ID      string          `json:"id"`
	Attempt int             `json:"attempt"`
	Stage   string          `json:"stage"`
	Base    string          `json:"base"`
	Head    json.RawMessage `json:"head"`
	Cents   *int            `json:"cents"`
	Patch   string          `json:"patch,omitempty"`
	Review
}

func request(ctx context.Context, s *Store, r Run) (Request, error) {
	q := Request{Protocol: 1, ID: r.ID, Attempt: r.Attempt, Issue: r.Issue, Title: r.Title, Criteria: r.Criteria,
		Stage: r.Worker.Stage, Base: r.Base, Cap: r.Worker.Cap}
	if q.Stage == "review" {
		diff, err := git(r.Repo, "diff", "--no-ext-diff", "--no-textconv", r.Base, r.Head, "--")
		if err != nil {
			return q, err
		}
		q.Diff = &diff
		q.Head = &r.Head
	} else if r.Attempt > 1 {
		history, err := s.History(ctx, r.ID)
		if err != nil {
			return q, err
		}
		for i := len(history) - 1; i > 0; i-- {
			e := history[i]
			if e.Kind != "retry" || e.Run.Attempt != r.Attempt {
				continue
			}
			old := history[i-1].Run
			var exit, head any
			if old.CI != nil {
				exit = old.CI.Exit
			}
			if old.Head != "" {
				head = old.Head
			}
			q.Feedback = map[string]any{"attempt": old.Attempt, "head": head, "review": old.Review, "exit": exit, "reason": e.Note}
			break
		}
	}
	return q, nil
}

// The DB is authoritative even when another CLI process requests cancellation.
// Process groups cover ordinary descendants on Linux and macOS, not detached jobs.
func process(ctx context.Context, s *Store, r Run, cwd, home string, argv []string, input []byte, timeout time.Duration) ([]byte, int, error) {
	if len(argv) == 0 || argv[0] == "" {
		return nil, -1, errors.New("missing executable")
	}
	timed, stop := context.WithTimeout(ctx, timeout)
	defer stop()
	work, cancel := context.WithCancelCause(timed)
	defer cancel(nil)
	cmd := exec.CommandContext(work, argv[0], argv[1:]...)
	cmd.Dir = cwd
	cmd.Env = append(childEnv(), "HOME="+home, "CI=true", "TMPDIR="+home)
	cmd.Stdin = bytes.NewReader(input)
	out := &limited{max: 2 << 20}
	cmd.Stdout = out
	if r.Worker.Stage == "check" {
		cmd.Stderr = out
	}
	cmd.SysProcAttr = &syscall.SysProcAttr{Setpgid: true}
	cmd.Cancel = func() error {
		err := syscall.Kill(-cmd.Process.Pid, syscall.SIGKILL)
		if errors.Is(err, syscall.ESRCH) {
			return os.ErrProcessDone
		}
		return err
	}
	cmd.WaitDelay = 2 * time.Second
	owns := func() error {
		c, done := context.WithTimeout(work, 3*time.Second)
		defer done()
		live, err := s.Get(c, r.ID)
		if err != nil {
			return err
		}
		if live.Attempt != r.Attempt || live.Worker == nil || live.Worker.Key != r.Worker.Key {
			return errStale
		}
		return nil
	}
	if err := owns(); err != nil {
		return nil, -1, err
	}
	if err := cmd.Start(); err != nil {
		return nil, -1, err
	}
	finished := make(chan error, 1)
	go func() { finished <- cmd.Wait() }()
	tick := time.NewTicker(100 * time.Millisecond)
	defer tick.Stop()
	for {
		select {
		case <-tick.C:
			if err := owns(); err != nil {
				cancel(err)
				<-finished
				return nil, -1, err
			}
		case err := <-finished:
			if cause := context.Cause(work); cause != nil {
				return nil, -1, cause
			}
			if out.overflow {
				return nil, -1, errors.New("process output exceeded 2 MiB")
			}
			var ex *exec.ExitError
			if err != nil && !errors.As(err, &ex) {
				return nil, -1, err
			}
			return out.buf.Bytes(), cmd.ProcessState.ExitCode(), nil
		}
	}
}

func adapt(ctx context.Context, s *Store, r Run, argv []string) (Action, error) {
	q, err := request(ctx, s, r)
	if err != nil {
		return Action{}, err
	}
	input, err := json.Marshal(q)
	if err != nil {
		return Action{}, err
	}
	home, err := os.MkdirTemp("", "esz-worker-")
	if err != nil {
		return Action{}, err
	}
	defer os.RemoveAll(home)
	buf, exit, err := process(ctx, s, r, r.Repo, home, argv, append(input, '\n'), 5*time.Minute)
	if err != nil {
		return Action{}, err
	}
	if exit != 0 {
		return Action{}, fmt.Errorf("adapter exit %d", exit)
	}
	var reply Reply
	if err = json.Unmarshal(buf, &reply); err != nil {
		return Action{}, fmt.Errorf("invalid adapter JSON: %w", err)
	}
	head, _ := json.Marshal(q.Head)
	if reply.ID != q.ID || reply.Attempt != q.Attempt || reply.Stage != q.Stage || reply.Base != q.Base ||
		!bytes.Equal(head, reply.Head) || reply.Cents == nil || !validMoney(*reply.Cents) {
		return Action{}, errors.New("invalid adapter identity or cost")
	}
	a := Action{Actor: r.Worker.Actor, Head: r.Head, Cost: *reply.Cents, Kind: "review"}
	if q.Stage == "implement" {
		a.Kind = "submit"
		a.Head, err = patchCommit(r, reply.Patch)
		return a, err
	}
	reply.Actor = a.Actor
	a.Review = &reply.Review
	return a, nil
}

func verify(ctx context.Context, s *Store, r Run) (a Action, err error) {
	root, err := os.MkdirTemp("", "esz-check-")
	if err != nil {
		return a, err
	}
	defer os.RemoveAll(root)
	dir := filepath.Join(root, "checkout")
	if _, err = git(r.Repo, "worktree", "add", "--quiet", "--detach", dir, r.Head); err != nil {
		return a, err
	}
	defer func() {
		_, cleanup := git(r.Repo, "worktree", "remove", "--force", dir)
		err = errors.Join(err, cleanup)
	}()
	out, exit, err := process(ctx, s, r, dir, root, r.Check, nil, 2*time.Minute)
	if err != nil {
		return a, err
	}
	head, err := git(dir, "rev-parse", "HEAD")
	if err != nil {
		return a, err
	}
	changes, err := git(dir, "status", "--porcelain", "--untracked-files=no")
	if err != nil {
		return a, err
	}
	if strings.TrimSpace(head) != r.Head || changes != "" {
		exit = 125
		out = append(out, []byte("\nTracked checkout changed during check")...)
	}
	if len(out) > 16000 {
		out = out[len(out)-16000:]
	}
	return Action{Kind: "verify", Actor: "local-ci", Head: r.Head, CI: &Result{Exit: exit, Output: string(out)}}, nil
}

func execute(ctx context.Context, s *Store, id string, n int, claim Action, argv []string) (Run, error) {
	claim.Kind = "claim"
	r, err := s.Apply(ctx, id, n, claim)
	if err != nil {
		return Run{}, err
	}
	var a Action
	if claim.Stage == "check" {
		a, err = verify(ctx, s, r)
	} else {
		a, err = adapt(ctx, s, r, argv)
	}
	// Finalize even on SIGINT, retaining the reservation for an uncertain cost.
	done, stop := context.WithTimeout(context.WithoutCancel(ctx), 10*time.Second)
	defer stop()
	if err == nil {
		err = ctx.Err()
	}
	if err == nil {
		a.Key = r.Worker.Key
		next, applyErr := s.Apply(done, id, n, a)
		if applyErr == nil {
			if a.Kind == "submit" {
				return next, pin(next)
			}
			return next, nil
		}
		if errors.Is(applyErr, errStale) {
			return next, applyErr
		}
		err = applyErr
	}
	next, releaseErr := s.Apply(done, id, n, Action{Kind: "failure", Key: r.Worker.Key})
	return next, errors.Join(err, releaseErr)
}
