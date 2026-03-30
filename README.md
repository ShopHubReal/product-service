# Product Service

Product catalog management service for ShopHub fashion marketplace.

## Overview

The Product Service handles all product-related operations including:
- Product CRUD operations (create, read, update, delete)
- Product variants (sizes, colors, SKUs)
- Product search and filtering
- Designer product management
- Integration with inventory and search services
- Event publishing to RabbitMQ

## Architecture

**Technology Stack:**
- FastAPI 0.109 (async Python web framework)
- SQLAlchemy 2.0 (ORM)
- PostgreSQL (database)
- RabbitMQ (message broker)
- Pydantic (data validation)

**Port:** 8001

**Database:** PostgreSQL (`products_db`)

## API Endpoints

### Products

```
POST   /api/products                      # Create product
GET    /api/products                      # List products (paginated, filtered)
GET    /api/products/{product_id}         # Get product by ID
GET    /api/products/designer/{designer_id}  # List designer's products
PUT    /api/products/{product_id}         # Update product
DELETE /api/products/{product_id}         # Soft delete (archive)
GET    /api/products/search               # Search products
```

### Variants

```
GET    /api/products/{product_id}/variants   # List variants
POST   /api/products/{product_id}/variants   # Create variant
PUT    /api/products/variants/{variant_id}   # Update variant
DELETE /api/products/variants/{variant_id}   # Delete variant
```

### Health

```
GET    /health                            # Health check
GET    /ready                             # Readiness probe
GET    /live                              # Liveness probe
```

## Database Schema

### Products Table

```sql
CREATE TABLE products (
    id UUID PRIMARY KEY,
    designer_id UUID NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    category VARCHAR(100),
    tags TEXT[],
    image_urls TEXT[],
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);
```

### Product Variants Table

```sql
CREATE TABLE product_variants (
    id UUID PRIMARY KEY,
    product_id UUID REFERENCES products(id),
    sku VARCHAR(100) UNIQUE NOT NULL,
    variant_name VARCHAR(100),
    price_adjustment DECIMAL(10, 2) DEFAULT 0,
    created_at TIMESTAMP
);
```

## Events Published

The service publishes events to RabbitMQ exchange `products`:

- `product.created` - When a new product is created
- `product.updated` - When a product is updated
- `product.deleted` - When a product is archived

Event consumers:
- **search-service**: Indexes products for full-text search
- **analytics-service**: Tracks product metrics (future)

## Dependencies

### Outbound Service Calls

- **auth-service**: `POST /api/auth/validate` - JWT validation
- **inventory-service**: `GET /api/inventory/stock/{product_id}` - Stock information
- **search-service**: `POST /api/search/index` - Index products

## Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:pass@host:5432/products_db

# RabbitMQ
RABBITMQ_URL=amqp://user:pass@host:5672/

# Service URLs
AUTH_SERVICE_URL=http://auth-service:8006
INVENTORY_SERVICE_URL=http://inventory-service:8003
SEARCH_SERVICE_URL=http://search-service:8002

# Server
HOST=0.0.0.0
PORT=8001
DEBUG=false

# Redis (optional)
REDIS_URL=redis://host:6379/0
```

## Development

### Local Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/products_db
export RABBITMQ_URL=amqp://guest:guest@localhost:5672/

# Run database migrations
alembic upgrade head

# Start the service
python main.py
```

### Docker

```bash
# Build image
docker build -t shophub/product-service:latest .

# Run container
docker run -p 8001:8001 \
  -e DATABASE_URL=postgresql://... \
  -e RABBITMQ_URL=amqp://... \
  shophub/product-service:latest
```

### API Documentation

Once running, visit:
- Swagger UI: http://localhost:8001/docs
- ReDoc: http://localhost:8001/redoc

## Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html
```

## Deployment

The service is deployed to Kubernetes with:
- 3 replicas for high availability
- Horizontal Pod Autoscaler (HPA)
- Database connection pooling
- Health checks for readiness/liveness

## Project Structure

```
product-service/
├── main.py                    # FastAPI application entry point
├── config.py                  # Configuration management
├── database.py                # Database connection and session
├── models/
│   ├── database.py           # SQLAlchemy ORM models
│   └── schemas.py            # Pydantic schemas
├── routers/
│   ├── products.py           # Product CRUD endpoints
│   ├── variants.py           # Variant endpoints
│   └── health.py             # Health check endpoints
├── services/
│   ├── product_service.py    # Business logic
│   ├── events.py             # RabbitMQ event publisher
│   └── http_client.py        # Inter-service HTTP client
├── Dockerfile
├── requirements.txt
└── README.md
```

## Contributing

1. Create feature branch from `main`
2. Make changes with tests
3. Submit PR for review
4. Deploy to staging for testing
5. Merge and deploy to production

## License

Copyright 2026 ShopHub Inc. All rights reserved.
