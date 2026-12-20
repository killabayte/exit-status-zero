package main

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"
)

// Never propagate the orchestrator's DB URLs or Git environment overrides.
func childEnv() []string {
	return []string{"PATH=" + os.Getenv("PATH"), "LANG=C", "GIT_CONFIG_NOSYSTEM=1", "GIT_CONFIG_GLOBAL=/dev/null", "GIT_TERMINAL_PROMPT=0"}
}
func git(dir string, args ...string) (string, error) { return gitInput(dir, "", nil, args...) }
func gitInput(dir, input string, extra []string, args ...string) (string, error) {
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", append([]string{"-c", "core.hooksPath=/dev/null"}, args...)...)
	cmd.Dir = dir
	cmd.Env = append(childEnv(), extra...)
	cmd.Stdin = strings.NewReader(input)
	out := &limited{max: 2 << 20}
	cmd.Stdout = out
	if err := cmd.Run(); err != nil {
		return "", fmt.Errorf("git %s: %w", args[0], err)
	}
	if out.overflow {
		return "", errors.New("git output exceeds 2 MiB")
	}
	return out.buf.String(), nil
}
func plan(ctx context.Context, s *Store, repo, ref string, task Task) (Run, error) {
	root, err := git(repo, "rev-parse", "--show-toplevel")
	if err != nil {
		return Run{}, err
	}
	root = strings.TrimSuffix(root, "\n")
	base, err := git(root, "rev-parse", "--verify", "--end-of-options", ref+"^{commit}")
	if err != nil {
		return Run{}, err
	}
	return s.Create(ctx, task, root, strings.TrimSpace(base))
}
func checkCandidate(r Run, sha string) error {
	if !shaRE.MatchString(sha) || sha == r.Base || len(sha) != len(r.Base) {
		return errTransition
	}
	kind, err := git(r.Repo, "cat-file", "-t", sha)
	if err != nil || strings.TrimSpace(kind) != "commit" {
		return errors.New("expected a full commit ID")
	}
	if _, err = git(r.Repo, "merge-base", "--is-ancestor", r.Base, sha); err != nil {
		return err
	}
	delta, err := git(r.Repo, "diff", "--no-ext-diff", "--no-textconv", "--shortstat", r.Base, sha, "--")
	if err != nil {
		return err
	}
	if strings.TrimSpace(delta) == "" {
		return errors.New("empty candidate")
	}
	return nil
}
func patchCommit(r Run, patch string) (string, error) {
	if !strings.HasPrefix(patch, "diff --git ") || strings.ContainsRune(patch, 0) {
		return "", errors.New("Git patch required")
	}
	dir, err := os.MkdirTemp("", "esz-index-")
	if err != nil {
		return "", err
	}
	defer os.RemoveAll(dir)
	env := []string{"GIT_INDEX_FILE=" + filepath.Join(dir, "index"),
		"GIT_AUTHOR_NAME=esz worker", "GIT_AUTHOR_EMAIL=worker@localhost",
		"GIT_COMMITTER_NAME=exit-status-zero", "GIT_COMMITTER_EMAIL=esz@localhost"}
	run := func(input string, args ...string) (string, error) { return gitInput(r.Repo, input, env, args...) }
	if _, err = run("", "read-tree", r.Base); err != nil {
		return "", err
	}
	if _, err = run(patch, "apply", "--cached", "--whitespace=nowarn", "-"); err != nil {
		return "", err
	}
	tree, err := run("", "write-tree")
	if err != nil {
		return "", err
	}
	raw, err := run(r.Title+"\n", "commit-tree", strings.TrimSpace(tree), "-p", r.Base)
	if err != nil {
		return "", err
	}
	sha := strings.TrimSpace(raw)
	return sha, checkCandidate(r, sha)
}
func pin(r Run) error {
	if r.Head == "" {
		return nil
	}
	_, err := git(r.Repo, "update-ref", "refs/heads/"+r.branch(), r.Head, strings.Repeat("0", len(r.Head)))
	if err != nil {
		return fmt.Errorf("candidate %s accepted, unable to pin branch %s: %w", r.Head, r.branch(), err)
	}
	return nil
}

func report(r Run) string {
	var b strings.Builder
	// Indent all user-provided lines so Markdown treats them as text.
	fmt.Fprintf(&b, "## Delivery record\n\nRun %s, attempt %d, %s\n\n    %s | %s\n\nBase %s\n\nHead %s\n\n", r.ID, r.Attempt, r.Phase, r.Issue, r.Title, r.Base, r.Head)
	for _, c := range r.Criteria {
		fmt.Fprintf(&b, "    [ ] %s\n", c)
	}
	fmt.Fprintf(&b, "\n    Builder %s\n", r.Author)
	if v := r.Review; v != nil {
		fmt.Fprintf(&b, "    Review %s | %s | %s\n", v.Actor, v.Verdict, v.Summary)
		for _, f := range v.Findings {
			fmt.Fprintf(&b, "    %s | %s\n", f.Severity, f.Message)
		}
	}
	if r.CI != nil {
		fmt.Fprintf(&b, "    Check exit %d\n", r.CI.Exit)
	}
	fmt.Fprintf(&b, "    Approval %s\n\nReported %d cents, held %d cents, budget %d cents.\n", r.Approval, r.Spent, r.Held, r.Budget)
	return b.String()
}

func deliver(ctx context.Context, s *Store, r Run, n int, sha, target string) (map[string]any, error) {
	if !r.approved(n, sha) {
		return nil, errTransition
	}
	target, err := filepath.Abs(target)
	if err != nil {
		return nil, err
	}
	staging, err := os.MkdirTemp(filepath.Dir(target), ".esz-delivery-")
	if err != nil {
		return nil, err
	}
	defer os.RemoveAll(staging)
	ctx, cancel := context.WithTimeout(ctx, 60*time.Second)
	defer cancel()
	file, err := os.OpenFile(filepath.Join(staging, "source.tar"), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		return nil, err
	}
	sum := sha256.New()
	cmd := exec.CommandContext(ctx, "git", "archive", "--format=tar", sha)
	cmd.Dir = r.Repo
	cmd.Env = childEnv()
	cmd.Stdout = io.MultiWriter(file, sum)
	err = cmd.Run()
	closeErr := file.Close()
	if err != nil || closeErr != nil {
		return nil, errors.Join(err, closeErr)
	}
	manifest := map[string]any{"run": r.ID, "attempt": n, "base": r.Base, "head": sha, "actor": r.Approval, "reviewer": r.Review.Actor, "ci": r.CI.Exit, "spent": r.Spent, "held": r.Held, "budgetCents": r.Budget, "sha256": fmt.Sprintf("%x", sum.Sum(nil))}
	data, err := json.MarshalIndent(manifest, "", "  ")
	if err != nil {
		return nil, err
	}
	if err = os.WriteFile(filepath.Join(staging, "manifest.json"), append(data, '\n'), 0600); err != nil {
		return nil, err
	}
	if err = os.WriteFile(filepath.Join(staging, "PR.md"), []byte(report(r)), 0600); err != nil {
		return nil, err
	}
	tx, err := s.db.BeginTx(ctx, nil)
	if err != nil {
		return nil, err
	}
	defer tx.Rollback()
	current, err := s.locked(ctx, tx, r.ID)
	if err != nil {
		return nil, err
	}
	if current.Version != r.Version || !current.approved(n, sha) {
		return nil, errStale
	}
	if _, err = os.Lstat(target); !os.IsNotExist(err) {
		return nil, errors.New("choose a new delivery directory")
	}
	if err = os.Rename(staging, target); err != nil {
		return nil, err
	}
	return manifest, tx.Commit()
}
