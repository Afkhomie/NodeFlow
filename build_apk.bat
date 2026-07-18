@echo off
cd c:\Users\Nischal\Desktop\NodeFlow\android
call gradlew.bat clean assembleDebug
if errorlevel 1 (
    echo BUILD FAILED
    exit /b 1
)
echo BUILD SUCCESSFUL
