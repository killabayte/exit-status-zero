package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"os/signal"
	"strconv"
	"syscall"
)

const usage = `esz · trusted single-host delivery pilot

 esz demo
 esz [standalone] run REPO TASK.json [BASE_REF]
 esz [standalone] status [ID] | history ID | report ID
 esz [standalone] runner ID ATTEMPT implement|review ACTOR CAP -- PROGRAM [ARGS...]
 esz [standalone] submit ID ATTEMPT SHA ACTOR CENTS
 esz [standalone] review ID REVIEW.json
 esz [standalone] check ID ATTEMPT SHA
 esz [standalone] approve ID ATTEMPT SHA ACTOR
 esz [standalone] retry|cancel ID ATTEMPT REASON
 esz [standalone] deliver ID ATTEMPT SHA NEW_DIR
 esz server                     read-only PostgreSQL API on loopback
 esz standalone server          read-only SQLite API on loopback

ESZ_DATABASE_URL selects PostgreSQL. Otherwise ESZ_DB selects the SQLite file.
Use standalone to force SQLite. Run only trusted projects and executables.`

func readJSON(path string, v any) error {
	f, err := os.Open(path)
	if err != nil {
		return err
	}
	defer f.Close()
	dec := json.NewDecoder(f)
	dec.DisallowUnknownFields()
	if err = dec.Decode(v); err != nil {
		return err
	}
	if dec.Decode(new(any)) != io.EOF {
		return errors.New("expected one JSON object")
	}
	return nil
}
func number(v string) (int, error) {
	n, err := strconv.Atoi(v)
	if err != nil || n < 0 {
		return 0, errors.New("expected nonnegative integer")
	}
	return n, nil
}

func command(ctx context.Context, s *Store, args []string) (any, error) {
	if len(args) == 0 {
		return nil, errors.New(usage)
	}
	name, p := args[0], args[1:]
	switch name {
	case "status":
		if len(p) == 0 {
			return s.List(ctx)
		}
		if len(p) == 1 {
			return s.Get(ctx, p[0])
		}
	case "run":
		if len(p) == 2 || len(p) == 3 {
			var task Task
			if err := readJSON(p[1], &task); err != nil {
				return nil, err
			}
			ref := "HEAD"
			if len(p) == 3 {
				ref = p[2]
			}
			return plan(ctx, s, p[0], ref, task)
		}
	case "history":
		if len(p) == 1 {
			return s.History(ctx, p[0])
		}
	case "report":
		if len(p) == 1 {
			r, err := s.Get(ctx, p[0])
			if err != nil {
				return nil, err
			}
			return report(r), nil
		}
	case "review":
		if len(p) == 2 {
			var v struct {
				ID      string `json:"id"`
				Attempt int    `json:"attempt"`
				Head    string `json:"head"`
				Cents   *int   `json:"cents"`
				Review
			}
			if err := readJSON(p[1], &v); err != nil {
				return nil, err
			}
			if v.ID != p[0] || v.Attempt < 1 || v.Cents == nil {
				return nil, errTransition
			}
			return s.Apply(ctx, v.ID, v.Attempt, Action{Kind: "review", Actor: v.Actor, Head: v.Head, Review: &v.Review, Cost: *v.Cents})
		}
	}
	if len(p) < 3 {
		return nil, errors.New(usage)
	}
	id := p[0]
	n, err := number(p[1])
	if err != nil || n < 1 {
		return nil, errors.New("positive attempt required")
	}
	switch name {
	case "submit":
		if len(p) == 5 {
			cost, err := number(p[4])
			if err != nil {
				return nil, err
			}
			r, err := s.Get(ctx, id)
			if err != nil {
				return nil, err
			}
			if err = checkCandidate(r, p[2]); err != nil {
				return nil, err
			}
			r, err = s.Apply(ctx, id, n, Action{Kind: "submit", Head: p[2], Actor: p[3], Cost: cost})
			if err != nil {
				return nil, err
			}
			return r, pin(r)
		}
	case "runner":
		if len(p) >= 7 && p[5] == "--" && (p[2] == "implement" || p[2] == "review") {
			cost, err := number(p[4])
			if err != nil {
				return nil, err
			}
			return execute(ctx, s, id, n, Action{Stage: p[2], Actor: p[3], Cost: cost}, p[6:])
		}
	case "check":
		if len(p) == 3 {
			return execute(ctx, s, id, n, Action{Stage: "check", Actor: "local-ci", Head: p[2]}, nil)
		}
	case "approve":
		if len(p) == 4 {
			return s.Apply(ctx, id, n, Action{Kind: name, Head: p[2], Actor: p[3]})
		}
	case "cancel", "retry":
		if len(p) == 3 {
			return s.Apply(ctx, id, n, Action{Kind: name, Reason: p[2]})
		}
	case "deliver":
		if len(p) == 4 {
			r, err := s.Get(ctx, id)
			if err != nil {
				return nil, err
			}
			return deliver(ctx, s, r, n, p[2], p[3])
		}
	}
	return nil, errors.New(usage)
}
func output(v any) error {
	if md, ok := v.(string); ok {
		_, err := fmt.Print(md)
		return err
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	return enc.Encode(v)
}

func cli(ctx context.Context, args []string) (int, error) {
	if len(args) == 0 || args[0] == "--help" || args[0] == "help" {
		return 0, output(usage + "\n")
	}
	if len(args) == 1 && args[0] == "demo" {
		return 0, demo(ctx)
	}
	if len(args) == 1 && args[0] == "demo-adapter" {
		return 0, fixture()
	}
	dsn := os.Getenv("ESZ_DATABASE_URL")
	local := args[0] == "standalone"
	if local {
		dsn = ""
		args = args[1:]
	}
	file := os.Getenv("ESZ_DB")
	if file == "" {
		file = ".agent-runs/go.sqlite"
	}
	server := len(args) == 1 && args[0] == "server"
	if server && !local && dsn == "" {
		return 1, errors.New("ESZ_DATABASE_URL required for server, use standalone server for SQLite")
	}
	s, err := openStore(file, dsn)
	if err != nil {
		return 1, err
	}
	defer s.db.Close()
	if server {
		return 0, serve(ctx, s)
	}
	v, err := command(ctx, s, args)
	if err != nil {
		return 1, err
	}
	if err = output(v); err != nil {
		return 1, err
	}
	if r, ok := v.(Run); ok && r.Phase == "blocked" && args[0] != "status" {
		return 2, nil
	}
	return 0, nil
}
func main() {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	code, err := cli(ctx, os.Args[1:])
	stop()
	if err != nil {
		fmt.Fprintln(os.Stderr, "esz:", err)
		code = 1
	}
	os.Exit(code)
}
