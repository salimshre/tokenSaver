@echo off
setlocal enabledelayedexpansion
echo ========================================
echo  Copy CODE files to tmp/ (for DeepSeek)
echo  Includes: .php .js .css .html
echo  Excludes: libraries, archives, backups,
echo            tests, .bat, docs, images, etc.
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

echo Copying code files from: %CD%
echo.

REM ----------------------------------------------------------------
REM STRATEGY: Whitelist approach
REM   - Only copy files with code extensions (.php .js .css .html)
REM   - Skip non-code folders (archive, data, parsedown, icons, etc.)
REM   - No renaming — if two files have the same name, the second
REM     is prefixed with its parent folder name (just for safety)
REM ----------------------------------------------------------------

REM === Define which extensions count as "code" ===
set "CODE_EXTS=.php .js .css .html"

REM === Define folders to SKIP (not your code) ===
REM   archive     = old versions
REM   data        = backups/data files
REM   parsedown   = third-party library
REM   icons       = image assets
REM   tests       = test files
REM   .agents     = agent config
REM   .git        = git internals
REM   .github     = github config
REM   public      = built/generated output
REM   tmp         = this script's output
REM   journal     = journal entries (empty, but just in case)
set "SKIP_DIRS=\archive\ \data\ \parsedown\ \icons\ \tests\ \.agents\ \.git\ \.github\ \public\ \tmp\ \journal\"

set "file_count=0"
set "skip_count=0"

REM Temp file to log skipped files for the preview at the end
set "skip_log=%TEMP%\copy_tmp_skipped_%RANDOM%.txt"
if exist "%skip_log%" del "%skip_log%"
type nul > "%skip_log%"

REM Walk through ALL files recursively
for /r %%F in (*) do (
    set "filepath=%%F"
    set "filename=%%~nxF"
    set "ext=%%~xF"
    set "skip=0"
    set "skip_reason="

    REM --- Check if extension is in the whitelist ---
    set "is_code=0"
    for %%E in (%CODE_EXTS%) do (
        if /i "%%~xF"=="%%E" set "is_code=1"
    )

    if "!is_code!"=="0" (
        set "skip=1"
        set "skip_reason=not code ext (!ext!)"
    )

    REM --- Check if file is inside a skipped folder ---
    if "!skip!"=="0" (
        for %%S in (%SKIP_DIRS%) do (
            echo !filepath! | findstr /i /c:"%%S" >nul 2>&1
            if not errorlevel 1 (
                set "skip=1"
                set "skip_reason=in skipped folder %%S"
            )
        )
    )

    if "!skip!"=="1" (
        set /a skip_count+=1
        REM Log the relative path by stripping the project root
        set "relpath=!filepath:%CD%\=!"
        echo   !relpath!  [!skip_reason!]>> "%skip_log%"
    ) else (
        REM --- Copy to tmp/ ---
        if exist "tmp\!filename!" (
            REM Duplicate name — prefix with parent folder
            for %%P in ("%%~dpF.") do set "parentname=%%~nxP"
            set "destname=!parentname!--!filename!"
            copy "%%F" "tmp\!destname!" >nul 2>&1
            if !errorlevel! equ 0 (
                set /a file_count+=1
                echo   !destname!  ^(from !filename!^)
            ) else (
                echo   WARNING: Failed to copy %%F
            )
        ) else (
            copy "%%F" "tmp\!filename!" >nul 2>&1
            if !errorlevel! equ 0 (
                set /a file_count+=1
                echo   !filename!
            ) else (
                echo   WARNING: Failed to copy %%F
            )
        )
    )
)

echo.
echo ========================================
echo  SKIPPED FILES PREVIEW
echo ========================================
type "%skip_log%"
echo.
echo ========================================
echo  SUMMARY
echo ----------------------------------------
echo  Code files copied: %file_count%
echo  Files skipped:     %skip_count%
echo ========================================
echo.

REM Clean up temp file
del "%skip_log%" >nul 2>&1

REM 3. Open tmp folder
echo Opening tmp folder in Explorer...
start explorer tmp
echo.
pause
