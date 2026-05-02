property pyScript : "/Applications/md-router.app/Contents/Resources/router.py"
property pyBin : "__PYTHON_BIN__"

on open of theFiles
    repeat with theFile in theFiles
        set fp to POSIX path of theFile
        do shell script (quoted form of pyBin) & " " & (quoted form of pyScript) & " --open " & (quoted form of fp)
    end repeat
end open

on run
    -- Launch the settings UI server in the background so this handler returns
    -- immediately. Otherwise it blocks the AppleScript event loop, preventing
    -- subsequent file-open events from being delivered.
    do shell script (quoted form of pyBin) & " " & (quoted form of pyScript) & " > /dev/null 2>&1 &"
end run
