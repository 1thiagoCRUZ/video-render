@echo off
rem Compila o motor e desenha os dois quadros aprovados a partir da biblioteca (Windows, Visual Studio 2022)
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
cd /d "%~dp0"
if not exist ..\out\quadros mkdir ..\out\quadros
cl /nologo /utf-8 /std:c++17 /EHsc /O2 desenhar.cpp /Fo..\out\ /Fe..\out\desenhar.exe || exit /b 1
for %%q in (dia noite) do (
  ..\out\desenhar.exe quadro ..\biblioteca quadros/%%q ..\out\quadros\%%q.ppm || exit /b 1
  ffmpeg -v error -y -i ..\out\quadros\%%q.ppm -vf "ass=quadro_%%q.ass" -frames:v 1 ..\out\quadros\%%q.png || exit /b 1
)
