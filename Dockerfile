FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY master/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY master/ .

# Create logs directory if it doesn't exist
RUN mkdir -p logs

# Make the startup script executable
RUN chmod +x start.sh

# Expose port for Django
EXPOSE 8001

# Command to run the startup script
CMD ["./start.sh"]