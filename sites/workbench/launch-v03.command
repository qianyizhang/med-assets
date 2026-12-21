#!/bin/zsh -f
set -eu
exec "${0:A:h}/launch.command" --combined "$@"
