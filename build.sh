#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate --no-input
python -c "import os, django; os.environ['DJANGO_SETTINGS_MODULE']='oversize.settings'; django.setup(); from tienda.models import Producto; raise SystemExit(0 if Producto.objects.exists() else 1)" || python manage.py cargar_datos
