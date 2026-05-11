# E-Commerce FastAPI

Full e-commerce REST API built with FastAPI + SQLite.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # set JWT_SECRET
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

## Endpoints

### Auth
| Method | Path | Description |
|--------|------|-------------|
| POST | /auth/register | Register a new user |
| POST | /auth/login | Login, get JWT token |
| GET | /auth/me | Get current user |

### Products
| Method | Path | Description |
|--------|------|-------------|
| GET | /products | List products (filter/search/paginate) |
| GET | /products/{id} | Get product by ID |
| GET | /products/category/{id} | Products by category |
| POST | /products | Create product (admin) |
| PUT | /products/{id} | Update product (admin) |
| DELETE | /products/{id} | Delete product (admin) |

### Orders
| Method | Path | Description |
|--------|------|-------------|
| GET | /orders | My orders (admin sees all) |
| GET | /orders/{id} | Get order by ID |
| GET | /orders/status/{status} | Orders by status (admin) |
| POST | /orders | Place order (deducts stock) |
| POST | /orders/{id}/cancel | Cancel order |
| PUT | /orders/{id}/status | Update status (admin) |
| DELETE | /orders/{id} | Delete order (admin) |

### Cart
| Method | Path | Description |
|--------|------|-------------|
| GET | /cart | Get cart items |
| GET | /cart/summary | Cart total & count |
| POST | /cart | Add item to cart |
| DELETE | /cart/{product_id} | Remove item |
| DELETE | /cart | Clear cart |

### Categories
| Method | Path | Description |
|--------|------|-------------|
| GET | /categories | List all categories |
| GET | /categories/{id} | Get category |
| POST | /categories | Create (admin) |
| PUT | /categories/{id} | Update (admin) |
| DELETE | /categories/{id} | Delete (admin) |

## Notes
- Admin: set `is_admin = 1` directly in the DB for the first user.
- JWT tokens are valid for 24 hours.
- Stock is automatically decremented on order and restored on cancellation.
