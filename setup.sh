#!/bin/bash

# Hyperliquid TWAP Indexer - Quick Setup Script

set -e

echo "=================================================="
echo "Hyperliquid TWAP Indexer - Setup"
echo "=================================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first:"
    echo "   https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first:"
    echo "   https://docs.docker.com/compose/install/"
    exit 1
fi

echo "✓ Docker is installed"
echo "✓ Docker Compose is installed"
echo ""

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "✓ .env file created"
    echo ""
    echo "📝 Note: You may want to edit .env to configure AWS credentials"
    echo "   if you want to sync data from S3 (requester pays)"
    echo ""
else
    echo "✓ .env file already exists"
    echo ""
fi

# Build and start services
echo "Building Docker images..."
docker-compose build

echo ""
echo "Starting services..."
docker-compose up -d

echo ""
echo "Waiting for services to be ready..."
sleep 10

# Check if services are running
if docker-compose ps | grep -q "Up"; then
    echo "✓ Services are running"
else
    echo "❌ Services failed to start. Check logs:"
    echo "   docker-compose logs"
    exit 1
fi

echo ""
echo "=================================================="
echo "Setup Complete!"
echo "=================================================="
echo ""
echo "API is now running at: http://localhost:8000"
echo "API Documentation: http://localhost:8000/docs"
echo ""
echo "Next steps:"
echo ""
echo "1. Run initial data sync (this may take a while):"
echo "   docker-compose exec api python sync.py sync --days 7"
echo ""
echo "2. Test the API:"
echo "   curl http://localhost:8000/health"
echo ""
echo "3. Query TWAPs for a user:"
echo "   curl http://localhost:8000/twaps/0xYourAddress"
echo ""
echo "4. Check logs:"
echo "   docker-compose logs -f api"
echo ""
echo "5. Stop services:"
echo "   docker-compose down"
echo ""
echo "=================================================="
