@echo off
rem Compila o motor e monta o rascunho (metade do tamanho) de um job: motor\rascunho.bat [job]
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
cd /d "%~dp0.."
set JOB=%1
if "%JOB%"=="" set JOB=4376a231-mxpiyplb
if not exist out mkdir out
cl /nologo /utf-8 /std:c++17 /EHsc /O2 motor\desenhar.cpp /Fo.\out\ /Fe.\out\desenhar.exe || exit /b 1
python motor\montagem.py jobs\%JOB% --motor out\desenhar.exe --saida out\rascunho_%JOB%.mp4
