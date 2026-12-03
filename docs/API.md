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

## Authorization and Permissions

The API uses role-based access control (RBAC) with three user roles:

- **ADMIN:** Full administrative access to users and tickets.
- **TECHNICIAN:** Handles tickets assigned to them.
- **CUSTOMER:** Creates and manages their own support requests.

### Access Control Matrix

| Endpoint                             | ADMIN                            | TECHNICIAN                         | CUSTOMER                         |
| ------------------------------------ | -------------------------------- | ---------------------------------- | -------------------------------- |
| `POST /auth/login`                   | Public                           | Public                             | Public                           |
| `GET /auth/me`                       | Own profile                      | Own profile                        | Own profile                      |
| `GET /auth/admin-check`              | Allowed                          | Forbidden                          | Forbidden                        |
| `GET /users/`                        | Allowed                          | Forbidden                          | Forbidden                        |
| `POST /users/`                       | Allowed                          | Forbidden                          | Forbidden                        |
| `GET /users/{user_id}`               | Any user                         | Own profile                        | Own profile                      |
| `PATCH /users/{user_id}`             | Any user                         | Own profile                        | Own profile                      |
| `PATCH /users/{user_id}/role`        | Allowed                          | Forbidden                          | Forbidden                        |
| `GET /users/{user_id}/history`       | Any user                         | Own history                        | Own history                      |
| `POST /tickets/`                     | Allowed                          | Allowed                            | Allowed                          |
| `GET /tickets/`                      | All tickets                      | Role-based filtering               | Role-based filtering             |
| `GET /tickets/{ticket_id}`           | According to ticket access rules | According to ticket access rules   | According to ticket access rules |
| `PATCH /tickets/{ticket_id}`         | Full update access               | Status updates on assigned tickets | Forbidden                        |
| `DELETE /tickets/{ticket_id}`        | Allowed                          | Forbidden                          | Forbidden                        |
| `POST /tickets/{ticket_id}/comments` | Ticket access required           | Ticket access required             | Ticket access required           |
| `GET /tickets/{ticket_id}/comments`  | Ticket access required           | Ticket access required             | Ticket access required           |
| `DELETE /comments/{comment_id}`      | Any comment                      | Own comments                       | Own comments                     |
| `GET /tickets/{ticket_id}/history`   | Ticket access required           | Ticket access required             | Ticket access required           |

### Additional Security Rules

- Inactive users cannot authenticate.
- Technicians can only update the status of tickets assigned to them.
- Customers cannot update tickets.
- Only administrators can change user roles.
- Only the comment author or an administrator can delete a comment.
- The last active administrator cannot be deactivated or demoted.
- Ticket and user history endpoints enforce resource access permissions.

Unauthorized requests return `401 Unauthorized` or `403 Forbidden`, depending on the authentication and authorization failure.

### Users

| Method | Endpoint                   | Description                    |
| ------ | -------------------------- | ------------------------------ |
| GET    | `/users/`                  | List users                     |
| POST   | `/users/`                  | Create a user                  |
| GET    | `/users/{user_id}`         | Retrieve a user                |
| PATCH  | `/users/{user_id}`         | Update user information        |
| PATCH  | `/users/{user_id}/role`    | Update a user's role           |
| GET    | `/users/{user_id}/history` | Retrieve user activity history |

#### Retrieve user history

Retrieve the audit history of a user, including changes made to their account information.

**Endpoint:** `GET /users/{user_id}/history`

**Path parameters:**

| Parameter | Type | Required | Description                   |
| --------- | ---- | -------- | ----------------------------- |
| `user_id` | UUID | Yes      | Unique identifier of the user |

**Access rules:**

- **ADMIN:** Can access any user's history.
- **TECHNICIAN:** Can access their own history.
- **CUSTOMER:** Can access their own history.

**Successful response — `200 OK`:**

Returns a list of history entries using the `UserHistoryResponse` schema.

**Example response:**

````json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440020",
    "user_id": "550e8400-e29b-41d4-a716-446655440001",
    "changed_by_id": "550e8400-e29b-41d4-a716-446655440002",
    "field_changed": "is_active",
    "old_value": "True",
    "new_value": "False",
    "created_at": "2026-12-03T12:00:00"
  }
]

### Tickets

| Method | Endpoint                       | Description                   |
| ------ | ------------------------------ | ----------------------------- |
| POST   | `/tickets/`                    | Create a ticket               |
| GET    | `/tickets/`                    | List tickets                  |
| GET    | `/tickets/{ticket_id}`         | Retrieve a ticket             |
| PATCH  | `/tickets/{ticket_id}`         | Update a ticket               |
| DELETE | `/tickets/{ticket_id}`         | Delete a ticket               |
| GET    | `/tickets/{ticket_id}/history` | Retrieve ticket audit history |

#### Create a ticket

Create a new support ticket. All authenticated roles can create tickets.

**Endpoint:** `POST /tickets/`

**Request Content-Type:** `application/json`

**Request body:**

| Field         | Type   | Required | Validation                          | Default  |
| ------------- | ------ | -------- | ----------------------------------- | -------- |
| `title`       | string | Yes      | 5–150 characters                    | —        |
| `description` | string | Yes      | Minimum 10 characters               | —        |
| `priority`    | string | No       | `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` | `MEDIUM` |

**Example request:**

```json
{
  "title": "Unable to connect to VPN",
  "description": "The VPN client fails to establish a connection when working remotely.",
  "priority": "HIGH"
}
````

**Example request using the default priority:**

```json
{
  "title": "Printer not responding",
  "description": "The office printer does not respond to print jobs."
}
```

**Authentication:** Bearer token required.

**Possible responses:**

| Status                     | Description                       |
| -------------------------- | --------------------------------- |
| `201 Created`              | Ticket successfully created       |
| `401 Unauthorized`         | Missing or invalid authentication |
| `422 Unprocessable Entity` | Request validation failed         |

**Successful response — `201 Created`:**

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "Unable to connect to VPN",
  "description": "The VPN client fails to establish a connection when working remotely.",
  "status": "OPEN",
  "priority": "HIGH",
  "created_by_id": "550e8400-e29b-41d4-a716-446655440001",
  "assigned_to_id": null,
  "created_at": "2026-12-03T11:30:00",
  "updated_at": "2026-12-03T11:30:00"
}
```

The response includes the ticket UUID, its initial status and priority, the creator's ID, the assigned technician (if any), and timestamps.

#### List tickets

Retrieve a paginated list of support tickets. Results are filtered according to the authenticated user's role.

**Endpoint:** `GET /tickets/`

**Query parameters:**

| Parameter | Type    | Required | Default | Validation        |
| --------- | ------- | -------- | ------- | ----------------- |
| `skip`    | integer | No       | `0`     | Minimum: 0        |
| `limit`   | integer | No       | `100`   | Between 1 and 100 |

**Access rules:**

- **ADMIN:** Can retrieve all tickets.
- **TECHNICIAN:** Can retrieve all tickets.
- **CUSTOMER:** Can retrieve only their own tickets.

**Example request:**

```bash
curl -X GET "http://localhost:8000/tickets/?skip=0&limit=20" \
  -H "Authorization: Bearer <access_token>"
```

**Successful response — `200 OK`:**

Returns a JSON array of ticket objects using the `TicketResponse` schema.

```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "title": "Unable to connect to VPN",
    "description": "The VPN client fails to establish a connection when working remotely.",
    "status": "OPEN",
    "priority": "HIGH",
    "created_by_id": "550e8400-e29b-41d4-a716-446655440001",
    "assigned_to_id": null,
    "created_at": "2026-12-03T11:30:00",
    "updated_at": "2026-12-03T11:30:00"
  }
]
```

**Possible responses:**

| Status                     | Description                       |
| -------------------------- | --------------------------------- |
| `200 OK`                   | Tickets retrieved successfully    |
| `401 Unauthorized`         | Missing or invalid authentication |
| `422 Unprocessable Entity` | Invalid pagination parameters     |

#### Retrieve a ticket

Retrieve a specific support ticket using its UUID.

**Endpoint:** `GET /tickets/{ticket_id}`

**Path parameters:**

| Parameter   | Type | Required | Description                     |
| ----------- | ---- | -------- | ------------------------------- |
| `ticket_id` | UUID | Yes      | Unique identifier of the ticket |

**Access rules:**

- **ADMIN:** Can access any ticket.
- **TECHNICIAN:** Can access any ticket.
- **CUSTOMER:** Can only access tickets they created.

**Example request:**

```bash
curl -X GET "http://localhost:8000/tickets/550e8400-e29b-41d4-a716-446655440000" \
  -H "Authorization: Bearer <access_token>"
```

**Successful response — `200 OK`:**

Returns a ticket object using the `TicketResponse` schema.

**Possible responses:**

| Status                     | Description                              |
| -------------------------- | ---------------------------------------- |
| `200 OK`                   | Ticket retrieved successfully            |
| `401 Unauthorized`         | Missing or invalid authentication        |
| `403 Forbidden`            | User does not have access to this ticket |
| `404 Not Found`            | Ticket does not exist                    |
| `422 Unprocessable Entity` | Invalid ticket UUID                      |

#### Update a ticket

Update an existing support ticket. Partial updates are supported: only the fields included in the request body are modified.

**Endpoint:** `PATCH /tickets/{ticket_id}`

**Path parameters:**

| Parameter   | Type | Required | Description                     |
| ----------- | ---- | -------- | ------------------------------- |
| `ticket_id` | UUID | Yes      | Unique identifier of the ticket |

**Request body:**

| Field            | Type           | Required | Validation / Allowed values                       |
| ---------------- | -------------- | -------- | ------------------------------------------------- |
| `title`          | string or null | No       | 5–150 characters                                  |
| `description`    | string or null | No       | Minimum 10 characters                             |
| `status`         | string or null | No       | `OPEN`, `IN_PROGRESS`, `PENDING`, `CLOSED`        |
| `priority`       | string or null | No       | `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`               |
| `assigned_to_id` | UUID or null   | No       | ID of an active technician, or `null` to unassign |

**Access rules:**

- **ADMIN:** Can update all fields.
- **TECHNICIAN:** Can only update `status` on tickets assigned to them.
- **CUSTOMER:** Cannot update tickets.

**Example request:**

```json id="5z5x2r"
{
  "status": "IN_PROGRESS",
  "priority": "HIGH",
  "assigned_to_id": "550e8400-e29b-41d4-a716-446655440002"
}
```

**Example request — technician:**

```json id="0x1v5n"
{
  "status": "PENDING"
}
```

**Additional behavior:**

- Changes to `status`, `priority` and `assigned_to_id` are recorded in ticket history.
- Assigning a new technician triggers an asynchronous email notification through Celery.
- Setting `assigned_to_id` to `null` removes the current assignment.

**Possible responses:**

| Status                     | Description                       |
| -------------------------- | --------------------------------- |
| `200 OK`                   | Ticket updated successfully       |
| `400 Bad Request`          | Invalid technician assignment     |
| `401 Unauthorized`         | Missing or invalid authentication |
| `403 Forbidden`            | Insufficient permissions          |
| `404 Not Found`            | Ticket does not exist             |
| `422 Unprocessable Entity` | Request validation failed         |

#### Delete a ticket

Permanently delete a support ticket. This operation is restricted to administrators.

**Endpoint:** `DELETE /tickets/{ticket_id}`

**Path parameters:**

| Parameter   | Type | Required | Description                     |
| ----------- | ---- | -------- | ------------------------------- |
| `ticket_id` | UUID | Yes      | Unique identifier of the ticket |

**Access rules:**

- **ADMIN:** Can delete any ticket.
- **TECHNICIAN:** Forbidden.
- **CUSTOMER:** Forbidden.

**Example request:**

```bash
curl -X DELETE "http://localhost:8000/tickets/550e8400-e29b-41d4-a716-446655440000" \
  -H "Authorization: Bearer <access_token>"
```

**Successful response — `204 No Content`:**

The ticket has been deleted successfully. No response body is returned.

**Additional behavior:**

Deleting a ticket also deletes its associated comments and ticket history through ORM cascade configuration.

**Possible responses:**

| Status                     | Description                       |
| -------------------------- | --------------------------------- |
| `204 No Content`           | Ticket deleted successfully       |
| `401 Unauthorized`         | Missing or invalid authentication |
| `403 Forbidden`            | Administrator privileges required |
| `404 Not Found`            | Ticket does not exist             |
| `422 Unprocessable Entity` | Invalid ticket UUID               |

### Comments

| Method | Endpoint                        | Description               |
| ------ | ------------------------------- | ------------------------- |
| POST   | `/tickets/{ticket_id}/comments` | Add a comment to a ticket |
| GET    | `/tickets/{ticket_id}/comments` | List ticket comments      |
| DELETE | `/comments/{comment_id}`        | Delete a comment          |

#### List ticket comments

Retrieve a paginated list of comments associated with a ticket. Comments are returned in chronological order.

**Endpoint:** `GET /tickets/{ticket_id}/comments`

**Path parameters:**

| Parameter   | Type | Required | Description                     |
| ----------- | ---- | -------- | ------------------------------- |
| `ticket_id` | UUID | Yes      | Unique identifier of the ticket |

**Query parameters:**

| Parameter | Type    | Required | Default | Validation        |
| --------- | ------- | -------- | ------- | ----------------- |
| `skip`    | integer | No       | `0`     | Minimum: 0        |
| `limit`   | integer | No       | `100`   | Between 1 and 100 |

**Access rules:**

The authenticated user must have permission to access the requested ticket.

**Example request:**

```bash
curl -X GET "http://localhost:8000/tickets/550e8400-e29b-41d4-a716-446655440000/comments?skip=0&limit=20" \
  -H "Authorization: Bearer <access_token>"
```

**Successful response — `200 OK`:**

Returns a JSON array of comments using the `CommentResponse` schema.

**Possible responses:**

| Status                     | Description                             |
| -------------------------- | --------------------------------------- |
| `200 OK`                   | Comments retrieved successfully         |
| `401 Unauthorized`         | Missing or invalid authentication       |
| `403 Forbidden`            | User does not have access to the ticket |
| `404 Not Found`            | Ticket does not exist                   |
| `422 Unprocessable Entity` | Invalid parameters                      |

#### Create a comment

Add a comment to an existing support ticket.

**Endpoint:** `POST /tickets/{ticket_id}/comments`

**Path parameters:**

| Parameter   | Type | Required | Description                     |
| ----------- | ---- | -------- | ------------------------------- |
| `ticket_id` | UUID | Yes      | Unique identifier of the ticket |

**Request body:**

| Field     | Type   | Required | Validation          |
| --------- | ------ | -------- | ------------------- |
| `content` | string | Yes      | Minimum 1 character |

**Example request:**

```json
{
  "content": "I have checked the network connection. The issue persists."
}
```

**Example response — `201 Created`:**

Returns the created comment using the `CommentResponse` schema.

**Access rules:**

The authenticated user must have access to the ticket.

**Possible responses:**

| Status                     | Description                             |
| -------------------------- | --------------------------------------- |
| `201 Created`              | Comment created successfully            |
| `401 Unauthorized`         | Missing or invalid authentication       |
| `403 Forbidden`            | User does not have access to the ticket |
| `404 Not Found`            | Ticket does not exist                   |
| `422 Unprocessable Entity` | Request validation failed               |

#### Delete a comment

Delete an existing comment. Only the comment author or an administrator can perform this operation.

**Endpoint:** `DELETE /comments/{comment_id}`

**Path parameters:**

| Parameter    | Type | Required | Description                      |
| ------------ | ---- | -------- | -------------------------------- |
| `comment_id` | UUID | Yes      | Unique identifier of the comment |

**Access rules:**

- **ADMIN:** Can delete any comment.
- **TECHNICIAN:** Can delete their own comments.
- **CUSTOMER:** Can delete their own comments.

**Example request:**

```bash
curl -X DELETE "http://localhost:8000/comments/550e8400-e29b-41d4-a716-446655440003" \
  -H "Authorization: Bearer <access_token>"
```

#### Retrieve ticket history

Retrieve the audit history of a support ticket, including changes to its status, priority and assigned technician.

**Endpoint:** `GET /tickets/{ticket_id}/history`

**Path parameters:**

| Parameter   | Type | Required | Description                     |
| ----------- | ---- | -------- | ------------------------------- |
| `ticket_id` | UUID | Yes      | Unique identifier of the ticket |

**Access rules:**

The authenticated user must have permission to access the requested ticket.

**Tracked fields:**

- `status`
- `priority`
- `assigned_to_id`

**Successful response — `200 OK`:**

Returns a list of history entries using the `TicketHistoryResponse` schema.

**Example response:**

```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440010",
    "ticket_id": "550e8400-e29b-41d4-a716-446655440000",
    "changed_by_id": "550e8400-e29b-41d4-a716-446655440001",
    "field_changed": "status",
    "old_value": "OPEN",
    "new_value": "IN_PROGRESS",
    "created_at": "2026-12-03T11:45:00"
  }
]
```

### Health

| Method | Endpoint  | Description            |
| ------ | --------- | ---------------------- |
| GET    | `/health` | Check API availability |

## Authentication Examples

### Login

Authenticate using username and password. The endpoint follows the OAuth2 password flow and expects form data.

**Endpoint:** `POST /auth/login`

**Request Content-Type:** `application/x-www-form-urlencoded`

**Request parameters:**

| Parameter  | Type   | Required | Description     |
| ---------- | ------ | -------- | --------------- |
| `username` | string | Yes      | User's username |
| `password` | string | Yes      | User's password |

**Example request:**

```bash
curl -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=sergio&password=your_password"
```

**Successful response — `200 OK`:**

```json
{
  "access_token": "eyJhbGciOi...",
  "token_type": "bearer"
}
```

**Error responses:**

| Status             | Description                    |
| ------------------ | ------------------------------ |
| `401 Unauthorized` | Incorrect username or password |
| `403 Forbidden`    | User account is inactive       |

### Authenticated requests

Use the returned access token in the `Authorization` header for protected endpoints.

```http
Authorization: Bearer <access_token>
```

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
