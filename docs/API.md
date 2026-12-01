# API Reference

Complete reference of the HelpDesk API endpoints.

**Base URL:** `http://localhost:8000`

**Interactive documentation:**

- Swagger UI: `/docs`
- ReDoc: `/redoc`

## Authentication

The API uses JWT Bearer authentication.

For protected endpoints, include the access token in the request header:

```http
Authorization: Bearer <access_token>
```

## Endpoints

### Authentication

| Method | Endpoint            | Description                                    |
| ------ | ------------------- | ---------------------------------------------- |
| POST   | `/auth/login`       | Authenticate a user and obtain an access token |
| GET    | `/auth/me`          | Retrieve the authenticated user's information  |
| GET    | `/auth/admin-check` | Check administrative access                    |

### Users

| Method | Endpoint                   | Description                    |
| ------ | -------------------------- | ------------------------------ |
| GET    | `/users/`                  | List users                     |
| POST   | `/users/`                  | Create a user                  |
| GET    | `/users/{user_id}`         | Retrieve a user                |
| PATCH  | `/users/{user_id}`         | Update user information        |
| PATCH  | `/users/{user_id}/role`    | Update a user's role           |
| GET    | `/users/{user_id}/history` | Retrieve user activity history |

### Tickets

| Method | Endpoint                       | Description                   |
| ------ | ------------------------------ | ----------------------------- |
| POST   | `/tickets/`                    | Create a ticket               |
| GET    | `/tickets/`                    | List tickets                  |
| GET    | `/tickets/{ticket_id}`         | Retrieve a ticket             |
| PATCH  | `/tickets/{ticket_id}`         | Update a ticket               |
| DELETE | `/tickets/{ticket_id}`         | Delete a ticket               |
| GET    | `/tickets/{ticket_id}/history` | Retrieve ticket audit history |

### Comments

| Method | Endpoint                        | Description               |
| ------ | ------------------------------- | ------------------------- |
| POST   | `/tickets/{ticket_id}/comments` | Add a comment to a ticket |
| GET    | `/tickets/{ticket_id}/comments` | List ticket comments      |
| DELETE | `/comments/{comment_id}`        | Delete a comment          |

### Health

| Method | Endpoint  | Description            |
| ------ | --------- | ---------------------- |
| GET    | `/health` | Check API availability |

## HTTP Status Codes

The API uses standard HTTP status codes:

| Status Code | Meaning                                        |
| ----------- | ---------------------------------------------- |
| 200         | Request completed successfully                 |
| 201         | Resource created successfully                  |
| 204         | Request completed without response content     |
| 400         | Invalid request                                |
| 401         | Authentication required or invalid credentials |
| 403         | Insufficient permissions                       |
| 404         | Resource not found                             |
| 422         | Request validation failed                      |
| 500         | Internal server error                          |

## Notes

- Protected endpoints require JWT authentication.
- Access permissions depend on the user's role.
- UUIDs are used to identify users and tickets.
- Request and response schemas are defined using Pydantic.

For detailed request and response schemas, use the interactive Swagger UI documentation at `/docs`.
