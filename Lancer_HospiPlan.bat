@echo off
title HospiPlan Pro - Serveur de Gestion Hospitaliere
echo ======================================================
echo    DEMARRAGE DE HOSPIPLAN PRO (MODE DEMO)
echo ======================================================
echo.

:: Verifier si un environnement virtuel existe et l'activer
if exist venv\Scripts\activate (
    echo Activation de l'environnement virtuel...
    call venv\Scripts\activate
)

:: Force la deconnexion de tous les utilisateurs pour la demo
echo Preparation d'une session propre...
python manage.py shell -c "from django.contrib.sessions.models import Session; Session.objects.all().delete()"

:: Lancer le navigateur
echo Ouverture de l'application...
start "" "http://127.0.0.1:8000/manage/"

:: Lancer le serveur Django
echo Lancement du serveur...
python manage.py runserver

pause
