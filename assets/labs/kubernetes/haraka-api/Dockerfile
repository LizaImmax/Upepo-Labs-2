FROM python:3.12-slim
WORKDIR /app
COPY app.py .
# Run as a normal user, not root.
USER 1000
EXPOSE 8080
CMD ["python", "app.py"]
