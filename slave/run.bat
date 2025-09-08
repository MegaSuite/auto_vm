echo Installing dependencies...
pip install -r requirements.txt

echo Starting Vending Machine Slave application...
python main.py

if %errorlevel% neq 0 (
    echo Application exited with error code %errorlevel%
)

pause
