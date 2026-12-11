@echo off
echo Starting Local MySQL 8.0 Server on port 3306...
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqld.exe" --datadir="%USERPROFILE%\.local_mysql\data" --port=3306 --console
pause
