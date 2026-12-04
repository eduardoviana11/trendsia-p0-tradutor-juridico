FROM python:3.12.7-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    OLLAMA_HOST=https://llm-internal.softex:9001 \
    OLLAMA_MODEL=qwen3.5:9b-q4_K_M \
    LLM_VERIFY_SSL=false

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .

CMD ["sh", "-c", "python -u -c \"import os, sys, time, requests, urllib3\nhost = os.getenv('OLLAMA_HOST', '').strip().rstrip('/')\nif not host.startswith(('http://', 'https://')):\n    sys.exit(0)\nverify = os.getenv('LLM_VERIFY_SSL', 'true').strip().lower() == 'true'\nif not verify:\n    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)\nfor i in range(1, 31):\n    try:\n        r = requests.get(f'{host}/api/tags', verify=verify, timeout=5)\n        if r.status_code not in (502, 503, 504):\n            break\n    except requests.exceptions.SSLError:\n        break\n    except requests.exceptions.RequestException:\n        pass\n    print(f'Aguardando servidor Ollama ficar disponível (tentativa {i}/30)...', flush=True)\n    if i < 30:\n        time.sleep(5)\"; TEXTO=\"${TEXTO_JURIDICO:-CLÁUSULA 8ª — DA RESCISÃO ANTECIPADA: O CONTRATANTE poderá resilir unilateralmente o presente instrumento mediante comunicação prévia por escrito com antecedência mínima de 30 (trinta) dias, ficando sujeito à multa compensatória equivalente a 20% (vinte por cento) do saldo remanescente das parcelas vincendas.}\"; echo \"Entrada enviada:\"; echo \"$TEXTO\"; echo \"\"; printf '%s\\n\\n' \"$TEXTO\" | python -u main.py"]
