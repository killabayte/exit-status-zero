package main

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"net/url"
	"os"
	"path/filepath"
	"time"

	_ "github.com/lib/pq"
	_ "github.com/mattn/go-sqlite3"
)

type Store struct {
	db *sql.DB
	pg bool
}
type Event struct {
	Kind string `json:"kind"`
	Note string `json:"note,omitempty"`
	Run  Run    `json:"run"`
}

const schema = `CREATE TABLE IF NOT EXISTS esz_runs (
 id TEXT PRIMARY KEY, version INTEGER NOT NULL, snapshot TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS esz_events (
 id TEXT NOT NULL REFERENCES esz_runs(id), version INTEGER NOT NULL,
 kind TEXT NOT NULL, note TEXT NOT NULL, snapshot TEXT NOT NULL,
 PRIMARY KEY (id, version)
);`

func openStore(file, dsn string) (*Store, error) {
	driver := "postgres"
	pg := dsn != ""
	if !pg {
		driver = "sqlite3"
		abs, err := filepath.Abs(file)
		if err != nil {
			return nil, err
		}
		if err = os.MkdirAll(filepath.Dir(abs), 0700); err != nil {
			return nil, err
		}
		u := url.URL{Scheme: "file", Path: abs}
		dsn = u.String() + "?_journal_mode=WAL&_busy_timeout=5000&_txlock=immediate&_foreign_keys=on"
	}
	db, err := sql.Open(driver, dsn)
	if err != nil {
		return nil, err
	}
	if pg {
		db.SetMaxOpenConns(8)
	} else {
		db.SetMaxOpenConns(1)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if _, err = db.ExecContext(ctx, schema); err != nil {
		db.Close()
		return nil, err
	}
	return &Store{db: db, pg: pg}, nil
}

type scanner interface{ Scan(...any) error }

func decodeRow(row scanner) (Run, error) {
	var payload string
	if err := row.Scan(&payload); err != nil {
		return Run{}, err
	}
	var r Run
	err := json.Unmarshal([]byte(payload), &r)
	return r, err
}
func (s *Store) Get(ctx context.Context, id string) (Run, error) {
	return decodeRow(s.db.QueryRowContext(ctx, "SELECT snapshot FROM esz_runs WHERE id=$1", id))
}
func (s *Store) List(ctx context.Context) ([]Run, error) {
	rows, err := s.db.QueryContext(ctx, "SELECT snapshot FROM esz_runs ORDER BY id")
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	runs := []Run{}
	for rows.Next() {
		r, err := decodeRow(rows)
		if err != nil {
			return nil, err
		}
		runs = append(runs, r)
	}
	return runs, rows.Err()
}
func (s *Store) History(ctx context.Context, id string) ([]Event, error) {
	rows, err := s.db.QueryContext(ctx, "SELECT kind,note,snapshot FROM esz_events WHERE id=$1 ORDER BY version", id)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var events []Event
	for rows.Next() {
		var e Event
		var payload string
		if err := rows.Scan(&e.Kind, &e.Note, &payload); err != nil {
			return nil, err
		}
		if err := json.Unmarshal([]byte(payload), &e.Run); err != nil {
			return nil, err
		}
		events = append(events, e)
	}
	if err := rows.Err(); err != nil {
		return nil, err
	}
	if len(events) == 0 {
		return nil, sql.ErrNoRows
	}
	return events, nil
}

// Both databases update the current snapshot and append evidence in one transaction.
// PostgreSQL locks one run. SQLite begins an immediate write transaction.
func (s *Store) locked(ctx context.Context, tx *sql.Tx, id string) (Run, error) {
	q := "SELECT snapshot FROM esz_runs WHERE id=$1"
	if s.pg {
		q += " FOR UPDATE"
	}
	return decodeRow(tx.QueryRowContext(ctx, q, id))
}
func commitEvent(ctx context.Context, tx *sql.Tx, r Run, kind, note string) (Run, error) {
	r.Version++
	r.Updated = time.Now().UTC().Format(time.RFC3339Nano)
	b, err := json.Marshal(r)
	if err != nil {
		return Run{}, err
	}
	q := "UPDATE esz_runs SET version=$1,snapshot=$2 WHERE id=$3"
	if r.Version == 1 {
		q = "INSERT INTO esz_runs(version,snapshot,id) VALUES($1,$2,$3)"
	}
	if _, err = tx.ExecContext(ctx, q, r.Version, string(b), r.ID); err != nil {
		return Run{}, err
	}
	if _, err = tx.ExecContext(ctx, "INSERT INTO esz_events(id,version,kind,note,snapshot) VALUES($1,$2,$3,$4,$5)", r.ID, r.Version, kind, note, string(b)); err != nil {
		return Run{}, err
	}
	return r, tx.Commit()
}
func (s *Store) Create(ctx context.Context, task Task, repo, base string) (Run, error) {
	if err := task.validate(); err != nil {
		return Run{}, err
	}
	if !shaRE.MatchString(base) || repo == "" {
		return Run{}, errTransition
	}
	tx, err := s.db.BeginTx(ctx, nil)
	if err != nil {
		return Run{}, err
	}
	defer tx.Rollback()
	r := Run{Task: task, Repo: repo, Base: base, ID: token(), Attempt: 1, Phase: "planned"}
	return commitEvent(ctx, tx, r, "create", "")
}
func (s *Store) Apply(ctx context.Context, id string, attempt int, a Action) (Run, error) {
	tx, err := s.db.BeginTx(ctx, nil)
	if err != nil {
		return Run{}, err
	}
	defer tx.Rollback()
	r, err := s.locked(ctx, tx, id)
	if err != nil {
		return Run{}, err
	}
	if r.Attempt != attempt || (a.Key != "" && (r.Worker == nil || r.Worker.Key != a.Key)) {
		note := fmt.Sprintf("%s ignored for attempt %d", a.Kind, attempt)
		next, err := commitEvent(ctx, tx, r, "stale", note)
		if err != nil {
			return Run{}, err
		}
		return next, errStale
	}
	if err = r.advance(a); err != nil {
		return Run{}, err
	}
	return commitEvent(ctx, tx, r, a.Kind, a.Reason)
}
