@echo off
echo Starting Local LLM Chat Application...
echo.
echo Make sure Ollama is running with: ollama serve
echo.
echo Installing dependencies...
pip install -r requirements.txt
echo.
echo Starting the web application...
python app.py
pause 