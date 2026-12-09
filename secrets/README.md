Құпия файлдарды жасау (репозиторийге коммиттелмейді):

    openssl rand -base64 24 > secrets/db_password.txt
    openssl rand -base64 24 > secrets/grafana_admin_password.txt
    chmod 0444 secrets/*.txt   # контейнердегі 70/999 UID оқи алуы үшін
