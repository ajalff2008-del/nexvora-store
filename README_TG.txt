NEXVORA STORE V1.0 — ДАСТУРИ ОҒОЗӢ

1) Насб дар Pydroid 3:
   - Pydroid 3-ро кушо.
   - Pip-ро кушо ва Flask-ро насб кун: Flask
   - ZIP-ро Extract кун.
   - Папкаи NEXVORA_STORE_V1-ро кушо ва app.py-ро иҷро кун.
   - Дар Chrome кушо: http://127.0.0.1:5000

2) Панели Admin:
   - Дар сайт Admin-ро пахш кун.
   - Пароли аввалия: 20103112
   - Пеш аз истифодаи воқеӣ паролро иваз кун:
     ADMIN_PASSWORD=пароли_нави_қавӣ

3) WhatsApp:
   - Рақамро дар формати байналмилалӣ, танҳо рақамҳо, гузор.
   - Дар Render Environment Variable соз:
     WHATSAPP_NUMBER = 992111301210

4) Барои Render:
   - Build Command: pip install -r requirements.txt
   - Start Command: gunicorn app:app
   - Дар Render Build Command: pip install -r requirements.txt
   - Start Command: gunicorn app:app
   - Environment Variables: SECRET_KEY (генератсия), ADMIN_PASSWORD (пароли худ), WHATSAPP_NUMBER (992111301210).
   - Файли render.yaml танзимоти намунавии Render-ро дорад.

ЭЗОҲ:
- Ин версияи аввалини корӣ аст: каталог, ҷустуҷӯ, категория, сабад,
  фармоиши WhatsApp ва панели админ барои илова/таҳрир/нест кардани мол.
- Барои нашри воқеӣ пароли Admin ва SECRET_KEY-ро иваз кун.
- Пардохти онлайн, сабти номи муштарӣ, чат ва пайгирии фармоиш ҳоло илова нашудаанд.
- Файлҳои сурат дар static/uploads нигоҳ дошта мешаванд.
- ЭЗОҲИ МУҲИМ: базаи SQLite ва суратҳои боршуда дар диски муваққатии Render метавонанд баъди redeploy/restart гум шаванд. Барои мағозаи доимӣ баъдтар PostgreSQL ва persistent storage пайваст мекунем.
