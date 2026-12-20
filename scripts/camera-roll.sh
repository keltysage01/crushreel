#!/bin/bash
# Pull videos from the Photos library (the camera roll) into the clips folder, so nobody has to upload anything.
# Usage: camera-roll.sh [--count] <from YYYY-MM-DD> [to YYYY-MM-DD]     (to = same day when left out)
#   --count   only say how many videos that day range has, copy nothing
# The first run makes macOS ask "Terminal wants to control Photos": Connor clicks OK once.
# iCloud videos that live only in the cloud are downloaded by Photos as they export, so a big day can take a while.
source "$(dirname "$0")/env.sh"
COUNT=0; [ "$1" = --count ] && { COUNT=1; shift; }
FROM="$1"; TO="${2:-$1}"
[[ "$FROM" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ && "$TO" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "Usage: camera-roll.sh [--count] YYYY-MM-DD [YYYY-MM-DD]"; exit 2; }
DEST="$REEL/clips"; mkdir -p "$DEST"
command -v ev >/dev/null 2>&1 && ev prep step "Looking in the camera roll: $FROM to $TO" 2>/dev/null
osascript - "$FROM" "$TO" "$DEST" "$COUNT" <<'APPLESCRIPT'
on mkdate(s, endOfDay)
	set d to current date
	set day of d to 1
	set year of d to (text 1 thru 4 of s) as integer
	set month of d to (text 6 thru 7 of s) as integer
	set day of d to (text 9 thru 10 of s) as integer
	if endOfDay then
		set time of d to 86399
	else
		set time of d to 0
	end if
	return d
end mkdate
on run argv
	set d1 to my mkdate(item 1 of argv, false)
	set d2 to my mkdate(item 2 of argv, true)
	set dest to POSIX file (item 3 of argv)
	set onlyCount to (item 4 of argv) is "1"
	-- Photos can't filter by date, so read every item's date, name and id at once (about 20 s for 35,000 items) and pick here
	tell application "Photos"
		set ds to date of every media item
		set fs to filename of every media item
		set ids to id of every media item
	end tell
	set pick to {}
	repeat with i from 1 to count of ds
		set d to item i of ds
		if d ≥ d1 and d ≤ d2 then
			set f to item i of fs
			if f ends with ".MOV" or f ends with ".mov" or f ends with ".MP4" or f ends with ".mp4" or f ends with ".M4V" or f ends with ".m4v" then set end of pick to item i of ids
		end if
	end repeat
	if onlyCount then return ((count of pick) as text) & " videos"
	if (count of pick) is 0 then return "0 videos"
	tell application "Photos"
		set vids to {}
		repeat with k in pick
			set end of vids to media item id k
		end repeat
		export vids to dest with using originals
	end tell
	return ((count of pick) as text) & " videos copied"
end run
APPLESCRIPT
