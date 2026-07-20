@echo off
setlocal enabledelayedexpansion
echo ========================================
echo  Copying project to tmp/ (FLAT - files only)
echo  Excludes: .gitignore matches, .agents,
echo  __pycache__, .venv, deploy, tests, versions
echo ========================================
echo.

REM Get the current directory (folder this .bat lives in)
set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

REM 1. Delete old tmp folder
if exist tmp (
    echo Removing old tmp folder...
    rmdir /s /q tmp
)

REM 2. Create fresh tmp folder
mkdir tmp
if not exist tmp (
    echo ERROR: Could not create tmp folder!
    pause
    exit /b 1
)

echo Copying files from: %CD%
echo.

REM ----------------------------------------------------------------
REM 3. Ask git which files it tracks/would-not-ignore.
REM    git already implements .gitignore matching correctly
REM    (globs, negation, nested .gitignore files, etc), so we let
REM    git do the filtering instead of re-implementing it by hand.
REM
REM    --cached  -> already-tracked files
REM    --others  -> untracked files
REM    --exclude-standard -> apply .gitignore / .git/info/exclude /
REM                          global gitignore rules
REM ----------------------------------------------------------------

where git >nul 2>&1
if errorlevel 1 (
    echo ERROR: git was not found on PATH. This script needs git
    echo installed to read .gitignore rules correctly.
    pause
    exit /b 1
)

if not exist ".gitignore" (
    echo WARNING: No .gitignore found in %CD% - continuing without it.
)

set "file_list=%TEMP%\copy_to_tmp_filelist_%RANDOM%.txt"

git ls-files --cached --others --exclude-standard > "%file_list%" 2>nul
if errorlevel 1 (
    echo ERROR: "git ls-files" failed. Is this folder a git repository?
    echo         ^(git init^) has to have been run here at least once.
    del "%file_list%" >nul 2>&1
    pause
    exit /b 1
)

set "file_count=0"
set "skip_count=0"
set "duplicate_count=0"

for /f "usebackq delims=" %%F in ("%file_list%") do (
    REM --- FIX: git always prints paths with forward slashes ("/").
    REM     Windows "copy" treats "/" as a SWITCH prefix (e.g. /Y),
    REM     not a path separator, so any path with "/" in it silently
    REM     fails to copy. Converting "/" -> "\" fixes every one of
    REM     the WARNING lines from before.
    set "relpath=%%F"
    set "relpath=!relpath:/=\!"
    set "skip_this=0"

    REM --- Manual excludes on top of whatever .gitignore already covers ---
    echo !relpath! | findstr /i /c:".agents\" /c:"^.agents\" >nul
    if not errorlevel 1 set "skip_this=1"

    echo !relpath! | findstr /i /c:"__pycache__\" >nul
    if not errorlevel 1 set "skip_this=1"

    echo !relpath! | findstr /i /c:".venv\" /c:"^.venv\" >nul
    if not errorlevel 1 set "skip_this=1"

    echo !relpath! | findstr /i /c:"deploy\" /c:"^deploy\" >nul
    if not errorlevel 1 set "skip_this=1"

    echo !relpath! | findstr /i /c:"tests\" /c:"^tests\" >nul
    if not errorlevel 1 set "skip_this=1"

    echo !relpath! | findstr /i /c:"versions\" /c:"^versions\" >nul
    if not errorlevel 1 set "skip_this=1"

    REM Never copy the tmp folder or this script itself
    echo !relpath! | findstr /i /c:"tmp\" /c:"^tmp\" >nul
    if not errorlevel 1 set "skip_this=1"

    echo !relpath! | findstr /i /c:"copy_to_tmp.bat" >nul
    if not errorlevel 1 set "skip_this=1"

    if "!skip_this!"=="1" (
        set /a skip_count+=1
    ) else (
        REM --- FLAT COPY: everything lands directly in tmp\, no subfolders ---
        for %%N in ("!relpath!") do (
            set "filename=%%~nxN"
            set "parentfolder=%%~dpN"
        )
        REM parentfolder currently looks like "Documentation\diagrams\" -
        REM strip trailing backslash and grab just the last folder name,
        REM used only if we need to de-duplicate a clashing filename.
        for %%P in ("!relpath!\..") do set "parentname=%%~nxP"

        if exist "tmp\!filename!" (
            REM Name already used by an earlier file - prefix with its
            REM parent folder name so nothing gets silently overwritten.
            set /a duplicate_count+=1
            set "destname=!parentname!_!filename!"
            copy "!relpath!" "tmp\!destname!" >nul 2>&1
            if !errorlevel! equ 0 (
                set /a file_count+=1
                echo Copied ^(renamed^): !relpath! -^> !destname!
            ) else (
                echo WARNING: Failed to copy: !relpath!
            )
        ) else (
            copy "!relpath!" "tmp\!filename!" >nul 2>&1
            if !errorlevel! equ 0 (
                set /a file_count+=1
            ) else (
                echo WARNING: Failed to copy: !relpath!
            )
        )
    )
)

del "%file_list%" >nul 2>&1

echo.
echo ========================================
echo  Copy complete!
echo  Files copied:      %file_count%
echo  Files skipped:     %skip_count%
echo  Duplicates renamed: %duplicate_count%
echo ========================================
echo.

REM 4. Open tmp folder
echo Opening tmp folder in Explorer...
start explorer tmp
echo.
echo Done! All files are flat in the tmp folder (no subfolders).
pause
