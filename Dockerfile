FROM python:3.12-slim

WORKDIR /app

# install dependencies first so Docker can cache this layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# copy the rest of the app 
COPY . .

# start the API, 0.0.0.0 so it's reachable from outside the container
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]