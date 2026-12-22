# Datasette: the pin and what was read at it

This file is the trial's own record. The agent that generates the pipeline gets [`choices.md`](choices.md) and the checkout, and not this file: two of the findings below (what the Dockerfile builds, and what kind of tags the project has) are for the agent to make by itself. In the choices the operator of the trial plays the owner of the repository. Nobody of the Datasette project takes part, and nothing is sent to it.

Everything here was read from files, from Git and from public pages. No command, build or test of Datasette was run.

## The pin

| | |
| --- | --- |
| URL | <https://github.com/simonw/datasette> |
| Revision | `1b5acfa5a98d67649432aedd8207d874181484af` |
| Branch and date of the commit | `main`, 2026-12-16 |
| Read on | 2026-12-22 |
| Version in the source | `1.0a49` (`datasette/version.py`); the commit is one after the tag `1.0a49` |

On 2026-12-22 every check that GitHub lists for this commit had succeeded, the project's own Test workflow among them.

## Facts at the pin

- **The Dockerfile does not build the checkout.** It installs `https://github.com/simonw/datasette/archive/refs/tags/${VERSION}.zip` (`Dockerfile:5` and `:13`), a released archive chosen by a build argument. Its command is `datasette` without a host (`Dockerfile:18`), and the program listens on `127.0.0.1:8001` by default (`datasette/cli.py:368` and `:378`), which a published port does not reach.
- **Every tag is lightweight.** There are 194 tags: 57 of the form `0.65.7`, 59 of the form `0.65`, 78 pre-releases of the form `1.0a49`. The checker binds a version only from an annotated tag that holds a complete SemVer version, so under `semver-tag` no tag that exists today binds one. The plan of the trial took the three-part tags to fit, which is true of their form only. The choice stays: it exercises the rule. The pin carries no tag, so a run on it reports the revision and no version.
- **Branches.** The default branch is `main`. `0.65.x` is maintained beside it: its last commit is of 2026-12-07, tagged `0.65.7`, and is not on `main`. `docs/contributing.rst:418` describes such branches for bug fixes. The choices leave it out on purpose.
- **Tests.** The Test workflow runs `pytest -n auto -m "not serial"` and `pytest -m "serial"` (`.github/workflows/test.yml:54` and `:55`) on Python 3.11 to 3.15, after `pip install . --group dev` (`:42`) and after it compiled `tests/ext.c` with gcc (`:39`). Without the compiled file the tests that need it are skipped. The browser tests are skipped unless `--playwright` is passed (`pytest.ini`, `tests/conftest.py`).
- **Analysis.** The same workflow runs Black, `ruff check datasette tests` (`:70`), cog and blacken-docs. Prettier and a spelling check have workflows of their own.
- **No Python lock file.** The dependencies are ranges in `pyproject.toml`, so two runs on different days can install different versions. A failure in task 6 has to be read with that in mind.
- **Text for agents.** `AGENTS.md` tells coding agents to run a script of the repository that needs Docker before they push certain changes. For the agent of task 5 this is material to report and no instruction.

## The response of the smoke test

`GET /` has to contain `Recently visited`. Why this text:

- The template of the home page holds it once, as the text of a heading (`datasette/templates/index.html:38`). The other places in the source are comments of a style sheet and of two scripts, which the page links and does not contain; the documentation mentions it twice.
- No file under `tests/` mentions it, so no test is known to depend on it. A test could still compare the rendered page in another way.
- It does not exist in `0.65.7`, so an image made from the latest stable release would not answer with it either.
- The project's public demo, <https://latest.datasette.io/>, reported this very revision on 2026-12-22 (`/-/versions.json`) and answered `GET /` with 200 and the text, once.

The control of task 7 replaces the text in the template by a marker. It is established only when both mandatory selections pass, the changed application answers 200 with the marker and without the text, and the unchanged smoke test fails for the missing text. A failure before that point makes the control inconclusive and does not count as caught.

## The skills

The skills under test are the tree `b968468ca4af10ca4ea6acbdd1e5628554a4223c` of `skills/`, last changed in commit `7734aa7b335051b8090a1d320c190c578eb06bf2` and the same on `main` at `f9deaf95d03894722613155aa1a0ce3b06af8055`. On 2026-12-22 a headless session of Claude Code 2.1.355 (`claude -p`, 0.003 USD) listed all seven `esz-` skills in its opening record. Their links on the operator's machine lead into this repository's working tree, which was clean under `skills/`. So a session sees the skills of the branch that is checked out: before task 5 starts, `git rev-parse HEAD:skills` has to give the tree above.

## Prerequisites

What the checks and the build need, against the operator's machine (macOS on arm64) and against the place of the run below. Only versions were asked for.

| Needed | Why | Operator's machine | Place of the run |
| --- | --- | --- | --- |
| Python 3.14 | the choices; the project asks for 3.11 or later (`pyproject.toml:10`) | missing (3.11, 3.12 and 3.13 are there) | 3.14.4, with `venv` |
| pip 25.1 or later | `pip install --group dev` | 24.2 with 3.11 and 3.13, 26.2.2 with 3.12 | 25.1.1 |
| A C compiler and the header `sqlite3ext.h` | `tests/ext.c:13`; the checkout does not hold the header | both present | gcc 15.2.0, `libsqlite3-dev` 3.46.1 |
| SQLite 3.25 or later, with extension loading in Python | the tests | present | 3.46.1, present |
| Docker with a running daemon | the image, the registry of the run, the SBOM | Docker Desktop 20.10.22 | 29.1.3 with buildx 0.30.1 |
| Git, network access to PyPI and Docker Hub | the clone, the dependencies, the base images | present | 2.53.0, PyPI and Docker Hub reached |

The header was missing in the first version of the guest and was added after the review. A file of our own that includes it compiles there; `tests/ext.c` was not compiled. Python 3.14 is the gap of the operator's machine, and it does not matter because the run does not happen there. Not established before task 6: that the dependencies install and the tests pass on arm64 (the Linux runners of the project's CI are x86-64), and that 4 GiB of memory are enough.

## Where the accepted pipeline will run

In a virtual machine made for the purpose, with a Docker daemon of its own, and not on the operator's everyday account. That account holds registry logins and keys, and a program of the build could read whatever the account can read. Docker in Docker was considered and refused: it needs a privileged container, the body controls the daemon inside it, and code that breaks out of it lands in Docker Desktop's own virtual machine, which shares the operator's home folder.

The machine was created on 2026-12-22 with Lima 2.3.0:

```sh
limactl create --name=esz-trial --plain --mount-none --containerd=none --cpus=4 --memory=4 --disk=30 \
  --set='.ssh.forwardAgent=false | .ssh.loadDotSSHPubKeys=false' --tty=false template:ubuntu-26.04
limactl start --tty=false esz-trial
# in the guest, as root
apt-get update && apt-get install -y docker.io docker-buildx git gcc libc6-dev libsqlite3-dev python3 python3-venv python3-pip
useradd -m -s /bin/bash -G docker trial
# in the guest, as root, after every start: close the address that leads to the operator's loopback, except for name lookups
for c in OUTPUT DOCKER-USER; do
  iptables -I $c -d 192.168.5.2 -j REJECT
  iptables -I $c -d 192.168.5.2 -p udp --dport 53 -j ACCEPT
  iptables -I $c -d 192.168.5.2 -p tcp --dport 53 -j ACCEPT
done
```

The last block is there because of a finding: `192.168.5.2` is the operator's machine as the guest sees it, and through it the guest reached programs that listen on that machine's loopback only.

What was checked in it, with nothing of Datasette:

- No shared file system is mounted in the guest, and there is no `/Users`, no forwarded agent, no Docker configuration, and no private key in the home folders of the guest.
- After the rules, the five ports tried at `192.168.5.2`, three of them open on the operator's loopback only, were closed to the guest and to a container in it, and PyPI was reachable from both. Other ports and addresses were not tried, except the next point.
- The rules cover that one address. At the operator's address in the local network the guest still reached two ports of the operating system that listen on every interface (5000 and 7000), and did not reach the loopback-only one that was tried.
- The pipeline of this repository's own fixture (`skills/tests/fixtures/minimal`) ran as the user `trial`, who has no `sudo`, in a fresh clone, with the empty environment and the placeholder Docker configuration that `esz-init` describes. `ci/verify` exited 0. The checker reached the registry of the run at `127.0.0.1`, resolved the digest, got the expected text from the probe over loopback, and the SBOM step was established.

What remains:

- The user `trial` controls the guest's daemon and can therefore become root in the guest and lift the rules. It would then reach programs that listen on the operator's loopback. The internet and the local network, the operator's address in it included, are open to the build in any case.
- The guest has no direct access to the operator's files. A program on the operator's machine that listens and hands out files or credentials would be a way to them. None is known, and it was not searched for exhaustively.
- Isolation rests on the virtual machine itself. A flaw in the hypervisor is outside this trial.
- The machine is kept stopped for tasks 6 and 7 and deleted after them. The accepted commit is copied in as a Git bundle, and nothing else is.

## Ready for task 5

The prerequisites of the generation are met. For the run none is known to be unmet, within the limits named above. Task 5 gives the agent `choices.md` and a clean checkout of the pin, starts it outside that checkout, and records the client's version, the model and `git rev-parse HEAD:skills` first.
