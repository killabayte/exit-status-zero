package main

import (
	"context"
	"database/sql"
	"encoding/json"
	"errors"
	"fmt"
	"net"
	"net/http"
	"os"
	"strconv"
	"time"
)

// The pilot API serves a projection only. Never return raw snapshots to a browser.
type view struct {
	ID      string `json:"id"`
	Issue   string `json:"issue"`
	Title   string `json:"title"`
	Attempt int    `json:"attempt"`
	Version int    `json:"version"`
	Phase   string `json:"phase"`
	Head    string `json:"head"`
	Stage   string `json:"stage"`
	Budget  int    `json:"budgetCents"`
	Spent   int    `json:"spent"`
	Held    int    `json:"held"`
	Updated string `json:"updated"`
	Event   string `json:"event,omitempty"`
}

func project(r Run, event string) view {
	v := view{ID: r.ID, Issue: r.Issue, Title: r.Title, Attempt: r.Attempt, Version: r.Version, Phase: r.Phase, Head: r.Head,
		Budget: r.Budget, Spent: r.Spent, Held: r.Held, Updated: r.Updated, Event: event}
	if r.Worker != nil {
		v.Stage = r.Worker.Stage
	}
	return v
}
func routes(s *Store, ui []byte) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, q *http.Request) {
		if err := s.db.PingContext(q.Context()); err != nil {
			http.Error(w, "store unavailable", 503)
			return
		}
		w.WriteHeader(http.StatusNoContent)
	})
	write := func(w http.ResponseWriter, rows []view, err error) {
		if errors.Is(err, sql.ErrNoRows) {
			http.Error(w, "unknown run", 404)
			return
		}
		if err != nil {
			http.Error(w, "store unavailable", 503)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(rows)
	}
	mux.HandleFunc("GET /v1/runs", func(w http.ResponseWriter, q *http.Request) {
		runs, err := s.List(q.Context())
		rows := make([]view, 0, len(runs))
		for _, r := range runs {
			rows = append(rows, project(r, ""))
		}
		write(w, rows, err)
	})
	mux.HandleFunc("GET /v1/runs/{id}/events", func(w http.ResponseWriter, q *http.Request) {
		events, err := s.History(q.Context(), q.PathValue("id"))
		rows := make([]view, 0, len(events))
		for _, e := range events {
			rows = append(rows, project(e.Run, e.Kind))
		}
		write(w, rows, err)
	})
	mux.HandleFunc("GET /{$}", func(w http.ResponseWriter, q *http.Request) {
		if len(ui) == 0 {
			http.Redirect(w, q, "/v1/runs", http.StatusTemporaryRedirect)
			return
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		fmt.Fprint(w, `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Runs · exit-status-zero</title><script type="module" src="/dashboard.js"></script></head><body><main>Loading runs…</main></body></html>`)
	})
	if len(ui) > 0 {
		mux.HandleFunc("GET /dashboard.js", func(w http.ResponseWriter, q *http.Request) {
			w.Header().Set("Content-Type", "text/javascript; charset=utf-8")
			_, _ = w.Write(ui)
		})
	}
	return http.HandlerFunc(func(w http.ResponseWriter, q *http.Request) {
		host, _, err := net.SplitHostPort(q.Host)
		if err != nil || host != "127.0.0.1" {
			http.Error(w, "local host required", 403)
			return
		}
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Content-Security-Policy", "default-src 'none'; script-src 'self'; connect-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
		mux.ServeHTTP(w, q)
	})
}

func serve(ctx context.Context, s *Store) error {
	port := 8787
	if raw := os.Getenv("ESZ_PORT"); raw != "" {
		n, err := strconv.Atoi(raw)
		if err != nil || n < 1 || n > 65535 {
			return errors.New("invalid ESZ_PORT")
		}
		port = n
	}
	var ui []byte
	if file := os.Getenv("ESZ_UI"); file != "" {
		data, err := os.ReadFile(file)
		if err != nil {
			return err
		}
		ui = data
	}
	ln, err := net.Listen("tcp4", fmt.Sprintf("127.0.0.1:%d", port))
	if err != nil {
		return err
	}
	srv := &http.Server{Handler: routes(s, ui), ReadHeaderTimeout: 5 * time.Second, WriteTimeout: 15 * time.Second, IdleTimeout: 30 * time.Second}
	fmt.Fprintln(os.Stderr, "Local inspection at http://"+ln.Addr().String())
	stop := context.AfterFunc(ctx, func() {
		drain, cancel := context.WithTimeout(context.Background(), 3*time.Second)
		defer cancel()
		_ = srv.Shutdown(drain)
	})
	defer stop()
	if err = srv.Serve(ln); errors.Is(err, http.ErrServerClosed) {
		return nil
	}
	return err
}
