@echo off
REM ═══════════════════════════════════════════════════════════════════
REM  STRAP BATCH EXPORT — Floor Model (mario0)
REM  Exports slab moments, beam forces, reactions, deflections
REM  Run this file as Administrator or double-click
REM ═══════════════════════════════════════════════════════════════════

SET STRAP_DIR=D:\strap_trial
SET MODEL_DIR=D:\Users\mario\Desktop\claude\Aya_Strap\1\mario0
SET SCRIPTS_DIR=D:\Users\mario\Desktop\claude\Aya_Strap\work\strap_scripts
SET EXPORT_DIR=D:\Users\mario\Desktop\claude\Aya_Strap\work\exported

REM ── Create export folder ─────────────────────────────────────
if not exist "%EXPORT_DIR%" mkdir "%EXPORT_DIR%"
echo.
echo ╔══════════════════════════════════════════════════════╗
echo ║   STRAP BATCH EXPORT — Floor Model (mario0)         ║
echo ╚══════════════════════════════════════════════════════╝
echo.
echo Model:   %MODEL_DIR%
echo Exports: %EXPORT_DIR%
echo.

REM ── Script 01: Slab moments + As ─────────────────────────────
echo [1/3] Exporting slab moments and reinforcement areas...
"%STRAP_DIR%\stbatch.exe" "%MODEL_DIR%" "%SCRIPTS_DIR%\01_export_slab_moments.inp"
if errorlevel 1 (
    echo    ERROR in script 01 — check model is solved
) else (
    echo    OK — slab_moments_*.txt written
)

REM ── Script 02: Beam forces ────────────────────────────────────
echo [2/3] Exporting beam forces and moments...
"%STRAP_DIR%\stbatch.exe" "%MODEL_DIR%" "%SCRIPTS_DIR%\02_export_beam_forces.inp"
if errorlevel 1 (
    echo    ERROR in script 02 — check beam elements exist
) else (
    echo    OK — beam_forces_*.txt written
)

REM ── Script 03: Reactions + deflections ───────────────────────
echo [3/3] Exporting support reactions and deflections...
"%STRAP_DIR%\stbatch.exe" "%MODEL_DIR%" "%SCRIPTS_DIR%\03_export_reactions_deflections.inp"
if errorlevel 1 (
    echo    ERROR in script 03
) else (
    echo    OK — reactions_*.txt and deflections_*.txt written
)

echo.
echo ════════════════════════════════════════════════════════
echo  EXPORT COMPLETE — check folder:
echo  %EXPORT_DIR%
echo ════════════════════════════════════════════════════════
echo.
echo Files produced:
dir "%EXPORT_DIR%\*.txt" /B 2>nul
echo.
pause
