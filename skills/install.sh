#!/bin/sh
# Link the ESZ skills where Claude Code and Codex look for the skills of a user.
#
#   skills/install.sh              link every esz-* skill for both agents
#   skills/install.sh --uninstall  remove the links that it made, and nothing else
#
# Claude Code reads ~/.claude/skills and Codex reads ~/.agents/skills. Set ESZ_CLAUDE_SKILLS or
# ESZ_CODEX_SKILLS to another directory to install there. A link points at this checkout, so the
# skills follow it; nothing is copied. Something that is already there under the name of a skill
# and is not our link is left alone and reported. Where one of the two directories is itself a
# link, the agent reads what it points to, and so the links are made there.
set -u

# The dot in these keeps a newline at the end of a path, which the shell would cut off.
start=$(pwd; echo .) && start=${start%??}
case $0 in */*) here=${0%/*}/ ;; *) here=./ ;; esac
here=$(CDPATH= cd -P -- "$here" && pwd -P && echo .) || exit 2
here=${here%??}
mode=${1:-install}
[ $# -le 1 ] || mode=
case $mode in
  install)
    if [ ! -r "$here" ] || [ ! -f "$here/esz-init/SKILL.md" ]; then
      printf 'esz: no skills can be read beside %s\n' "$0" >&2
      exit 2
    fi ;;
  --uninstall) ;;
  *) printf 'usage: %s [--uninstall]\n' "$0" >&2; exit 2 ;;
esac

exists() { [ -e "$1" ] || [ -L "$1" ]; }

# Whether nothing stands at a path. What a directory hides that may not be searched is not absent.
absent() {
  seen=$1
  until exists "$seen"; do seen=${seen%/*}; seen=${seen:-/}; done
  [ "$seen" != "$1" ] && [ -d "$seen" ] && [ -x "$seen" ]
}

cannot_be_read() {
  printf 'esz: %s cannot be read\n' "$1" >&2
  failed=1
}

# Set $points_to to the target of a link. A link that cannot be read fails the whole run.
read_link() {
  points_to=$(readlink -n "$1" && echo .) || { cannot_be_read "$target/$1"; return 1; }
  points_to=${points_to%.}
}

# Whether a path is our link for $name.
is_ours() { [ -L "$1" ] && read_link "$1" && [ "$points_to" = "$here/$name" ]; }

lower() { printf '%s.' "$1" | tr '[:upper:]' '[:lower:]'; }

# Whether an entry is our link, and set $name to the name that it was made with. The entry may be
# spelled in another way where the file system takes upper and lower case for the same.
is_made_here() {
  [ -L "$1" ] && read_link "$1" || return 1
  case $points_to in "$here"/esz-*) name=${points_to##*/} ;; *) return 1 ;; esac
  [ "$(lower "$name")" = "$(lower "$1")" ] && is_ours "$name"
}

left_alone() {
  printf 'esz: %s/%s %s and is not a link to this checkout: left alone\n' "$target" "$name" "$1" >&2
}

# Between a look at the link and its removal another program can put something of its own there. So
# the entry is moved into a new directory beside it, looked at again and removed only there; that
# directory is ours alone, and no other program is expected to work in it. What is not ours goes
# back with ln, which overwrites nothing. A folder cannot go back in that way, and mv could replace
# what took its name: like everything whose name was taken again, it stays where it was moved to,
# and the message says where.
remove_link() {
  aside=$(mktemp -d .esz-XXXXXX) || return 1
  removed=1
  trap '' HUP INT TERM
  if mv "$name" "$aside/"; then
    if is_ours "$aside/$name"; then
      rm "${aside:?}/${name:?}" && removed=0
    elif { [ -L "$aside/$name" ] || [ ! -d "$aside/$name" ]; } && ln -P "$aside/$name" ./; then
      rm "${aside:?}/${name:?}" && left_alone 'was replaced meanwhile'
    else
      place=$(pwd -P; echo .)
      printf 'esz: %s/%s was replaced meanwhile, and what was there could not go back: it is %s/%s/%s\n' \
        "$target" "$name" "${place%??}" "$aside" "$name" >&2
    fi
  fi
  exists "$aside/$name" || rmdir "$aside"
  trap - HUP INT TERM
  return "$removed"
}

failed=0
for target in "${ESZ_CLAUDE_SKILLS:-$HOME/.claude/skills}" "${ESZ_CODEX_SKILLS:-$HOME/.agents/skills}"; do
  case $target in /*) ;; *) target=$start/$target ;; esac
  # With a slash at its end the path of a link would mean only what the link points to.
  while [ "$target" != "${target%/}" ] && [ "$target" != / ]; do target=${target%/}; done
  if [ "$mode" = install ]; then
    mkdir -p "$target" || { failed=1; continue; }
  elif absent "$target"; then
    continue
  fi
  # Every name below is relative to the directory itself, whatever its path comes to mean.
  if ! cd -P "$target" || [ ! -r . ]; then
    cannot_be_read "$target"
    continue
  fi
  if [ "$mode" = install ]; then
    for skill in "$here"/esz-*/; do
      skill=${skill%/}
      name=${skill##*/}
      if [ ! -f "$skill/SKILL.md" ] || [ ! -r "$skill/SKILL.md" ]; then
        printf 'esz: %s/SKILL.md cannot be read: not linked\n' "$skill" >&2
        failed=1
      elif is_ours "$name"; then
        printf 'kept    %s/%s\n' "$target" "$name"
      elif exists "$name"; then
        left_alone 'exists'
        failed=1
      else
        # Named by its directory, ln fails when the name was taken meanwhile and never links into it.
        ln -s "$here/$name" ./ && printf 'linked  %s/%s\n' "$target" "$name" || failed=1
      fi
    done
  else
    # The links themselves are looked for, and not the skills: a skill may have left the checkout.
    for entry in [Ee][Ss][Zz]-*; do
      if is_made_here "$entry"; then
        remove_link && printf 'removed %s/%s\n' "$target" "$name" || failed=1
      elif exists "$entry" && [ -e "$here/$entry" ]; then
        name=$entry
        left_alone 'exists'
        failed=1
      fi
    done
  fi
  # In a directory that was closed meanwhile the rest looked as if it was not there.
  [ -r . ] && [ -x . ] || cannot_be_read "$target"
done
exit "$failed"
