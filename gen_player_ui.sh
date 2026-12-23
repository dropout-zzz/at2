#!/bin/bash
#
# Generate UI code for Qt required by player app.
# This needs to be ran when player.ui changed or
#  when ui_player.py does not yet exist.

set -e

if [ $# -gt 0 ]
then
  echo "usage: $0" >&2
  exit 1
fi

dot_uic="$(qmake6 -query QT_INSTALL_LIBEXECS)/uic"

if [ ui_player.py -nt player.ui \
     -a ui_player.py -nt "$0" ]
then
  # already up-to-date
  exit 0
fi

(set -x;
 $dot_uic -o ui_player.py -g python player.ui)

exit 0
