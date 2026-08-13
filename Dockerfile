FROM python:3.12-slim

WORKDIR /app

# Install uv
RUN pip install --no-cache-dir uv

# Copy the application.
# .dockerignore keeps local/dev/raw artifacts out of the image.
COPY . .

# Install the locked Python dependencies.
RUN uv sync --frozen

# Make the uv virtual environment available to the container process.
ENV PATH="/app/.venv/bin:$PATH"

# Gradio must listen on all interfaces inside Docker.
ENV GRADIO_SERVER_NAME="0.0.0.0"
ENV GRADIO_SERVER_PORT="7860"

EXPOSE 7860

CMD ["python", "app.py"]
