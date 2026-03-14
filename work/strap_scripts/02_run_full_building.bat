@echo off
REM ═══════════════════════════════════════════════════════════════════
REM  STRAP BATCH EXPORT — Full 14-Story Building (mario.ZIP)
REM  Exports seismic results, base reactions, story drifts
REM  IMPORTANT: Run on full building model only, NOT mario0
REM ═══════════════════════════════════════════════════════════════════

SET STRAP_DIR=D:\strap_trial
REM ← Update this to wherever you extract mario.ZIP
SET MODEL_DIR=D:\Users\mario\Desktop\claude\Aya_Strap\1\mario_full
SET SCRIPTS_DIR=D:\Users\mario\Desktop\claude\Aya_Strap\work\strap_scripts
SET EXPORT_DIR=D:\Users\mario\Desktop\claude\Aya_Strap\work\exported

if not exist "%EXPORT_DIR%" mkdir "%EXPORT_DIR%"

echo.
echo ╔══════════════════════════════════════════════════════╗
echo ║   STRAP BATCH EXPORT — Full 14-Story Building       ║
echo ╚══════════════════════════════════════════════════════╝
echo.
echo Model:   %MODEL_DIR%
echo.

echo Exporting full building results (Phase 4 + 5)...
"%STRAP_DIR%\stbatch.exe" "%MODEL_DIR%" "%SCRIPTS_DIR%\04_export_full_building.inp"
if errorlevel 1 (
    echo    ERROR — ensure mario.ZIP is extracted and model is solved
    echo    Expected model folder: %MODEL_DIR%
) else (
    echo    OK — building results exported
)

echo.
echo Files produced:
dir "%EXPORT_DIR%\building_*.txt" "%EXPORT_DIR%\base_*.txt" "%EXPORT_DIR%\story_*.txt" /B 2>nul
echo.
pause
