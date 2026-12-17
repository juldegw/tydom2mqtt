FROM fmartinou/tydom2mqtt:3.5.3
COPY MessageHandler.py /app/tydom/MessageHandler.py
COPY test_actions.py /tmp/test_actions.py
RUN PYTHONPATH=/app python /tmp/test_actions.py && rm /tmp/test_actions.py
COPY Configuration.py /app/configuration/Configuration.py
COPY TydomClient.py /app/tydom/TydomClient.py
COPY test_local_credentials.py /tmp/test_local_credentials.py
RUN PYTHONPATH=/app python /tmp/test_local_credentials.py && rm /tmp/test_local_credentials.py
