# Lecture 09A, slides A10-A13: build once, run with a mounted data folder.
FROM python:3.12-slim
WORKDIR /code
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY dialin_api/ ./dialin_api/
COPY frontend/ ./frontend/
# The SQLite file goes to DATA_DIR; mount a host folder there so data survives a new container.
ENV DATA_DIR=/data
EXPOSE 8000
CMD ["uvicorn", "dialin_api.main:app", "--host", "0.0.0.0"]
