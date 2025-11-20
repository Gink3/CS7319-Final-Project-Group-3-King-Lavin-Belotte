# Warehouse Inventory System

This is a warehouse inventory management system built to compare two different ways of structuring software. Both a Layered Architecture (in the selected folder) and a Microservices Architecture (in the unselected folder) are implemented to compare how they stack up against each other in practice.

---

## 1. What You Need to Run This

### Platform Info

The system is built using Python 3.11 or newer. It should work on Windows, Mac, or Linux. You'll need pip to install the dependencies.

### Getting Python Set Up

First, you need Python installed:

1. Go to https://www.python.org/downloads/ and download Python 3.11 or later for your computer
2. When installing, make sure to check the box that says "Add Python to PATH" - this is important
3. After installing, open a terminal and type:
   ```
   python --version
   ```
   You should see something like "Python 3.11.x" or higher.

### Setting Up the Project

Use a virtual environment to keep things clean:

1. Create a virtual environment:
   ```
   # On Windows
   python -m venv .venv
   .venv\Scripts\activate

   # On Mac or Linux
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install the dependencies:

   For the Selected Architecture (the layered one):
   ```
   cd selected
   pip install -r requirements.txt
   ```

   For the Unselected Architecture (the microservices one):
   ```
   cd unselected
   pip install -r requirements.txt
   ```

The main packages you'll need are:
- fastapi - for building the API servers
- uvicorn - to run the FastAPI servers
- pydantic - for data validation
- PySide6 - for the desktop GUI (only needed for selected architecture)
- Flask - for the web interface (only needed for unselected architecture)
- flask-cors - for handling CORS in the web app
- requests - for making HTTP calls
- httpx - for async HTTP calls (only needed for unselected architecture)

---

## 2. Compiling the Code

Python is an interpreted language, so there's no compilation step. You just need to make sure the dependencies are installed and the databases get set up. The databases will be created automatically the first time you run either architecture.

The code is organized like this:
- Selected Architecture is in the selected folder
- Unselected Architecture is in the unselected folder
- Both can run at the same time since they use different ports

---

## 3. Running the System

### Selected Architecture (Layered)

This one is pretty simple to run. Just do:

```
cd selected
python main.py
```

That single command will:
1. Set up the SQLite database if it doesn't exist
2. Start the Business Logic API server on port 9000 in the background
3. Open the desktop GUI application

The ports it uses:
- Business Logic API: http://localhost:9000
- Logic Interface: http://localhost:9001
- The GUI is a desktop app, so no port needed

If you want to run things separately for some reason, you can:

Start the Business Logic API by itself:
```
cd selected
python -m uvicorn api.main:app --host 0.0.0.0 --port 9000
```

Start the Logic Interface by itself:
```
cd selected
python -m uvicorn presentation.logic_interface.main:app --host 0.0.0.0 --port 9001
```

### Unselected Architecture (Microservices)

This one starts multiple services, so a script is provided to start everything:

```
cd unselected
python start_all_services.py
```

This will start:
1. All the microservices (Inventory, Notifications, Reporting, Auth) on ports 8005 through 8008
2. The Orchestrating Service on port 8002
3. The web interface on port 8000

The ports it uses:
- Presentation Service (web UI): http://localhost:8000
- Orchestrating Service: http://localhost:8002
- Inventory Service: http://localhost:8005
- Notification Service: http://localhost:8006
- Reporting Service: http://localhost:8007
- Auth Service: http://localhost:8008

If you want to start things manually:

Start all the microservices:
```
cd unselected/domain/repositories
python start_all_apps.py
```

Start the Orchestrating Service:
```
cd unselected
python -m uvicorn orchestrating_service.main:app --host 0.0.0.0 --port 8002
```

Start the web interface:
```
cd unselected/presentation_service
python app.py
```

### Running Both at the Same Time

You can run both architectures at the same time since they use different ports:
- Selected uses ports 9000 and 9001
- Unselected uses ports 8000, 8002, and 8005 through 8008

To access them:
- Selected Architecture: The desktop GUI will open automatically
- Unselected Architecture: Open your web browser and go to http://localhost:8000

---

## 4. How the Two Architectures Compare

### Selected Architecture: Layered Architecture

Here's how it's structured:

```
Presentation Layer (Desktop GUI using PySide6)
    calls methods directly
Logic Interface Layer (FastAPI on port 9001)
    makes HTTP REST API calls
Business Logic Layer (FastAPI on port 9000)
    talks directly to database
Data Layer (SQLite Database)
```

What makes this architecture different:
- Everything is tightly connected - the layers talk to each other through well-defined interfaces
- The Presentation layer calls the Logic Interface directly (no HTTP between them)
- All the data lives in one SQLite database
- Everything runs in one process (except the API servers which run in background threads)
- It's a desktop application using PySide6
- All the business rules are in one place

The main parts:
- Presentation Layer: Desktop GUI with pages for products, inventory, orders, users, reports, and dashboard
- Logic Interface Layer: Services that bridge the GUI and the API
- Business Logic Layer: FastAPI REST API with services and repositories
- Data Layer: SQLite database

How they communicate:
- Presentation to Logic Interface: Direct Python method calls (in-process)
- Logic Interface to Business Logic: HTTP REST API calls
- Business Logic to Data: Direct SQLite connections

### Unselected Architecture: Microservices Architecture

Here's how this one is structured:

```
Presentation Service (Flask web app on port 8000)
    makes HTTP REST API calls
Orchestrating Service (FastAPI on port 8002)
    makes HTTP REST API calls (async) to:
    - Inventory Service (Flask on port 8005) -> inventory.db
    - Notification Service (Flask on port 8006) -> notifications.db
    - Reporting Service (Flask on port 8007) -> reporting.db
    - Auth Service (Flask on port 8008) -> auth.db
```

What makes this architecture different:
- Everything is loosely connected - services talk via HTTP REST APIs
- Each service is independent and has its own database
- Each service runs as its own separate process
- It's a web-based interface you access through a browser
- There's an orchestrating service that coordinates everything
- The orchestrator uses async calls so it can talk to multiple services at once

The main parts:
- Presentation Service: Flask web app with HTML templates
- Orchestrating Service: FastAPI service that routes and combines requests
- Microservices: Separate Flask services for Inventory, Notifications, Reporting, and Auth
- Databases: Each service has its own SQLite database

How they communicate:
- Presentation to Orchestrating: HTTP REST API calls
- Orchestrating to Microservices: HTTP REST API calls using async/await
- Microservices to Databases: Direct SQLite connections

### Side by Side Comparison

| Aspect | Selected (Layered) | Unselected (Microservices) |
|--------|-------------------|---------------------------|
| UI Type | Desktop GUI (PySide6) | Web UI (Flask/HTML) |
| Deployment | Single process | Multiple processes |
| Database | One shared database | Multiple databases (one per service) |
| Communication | Direct calls + HTTP | All HTTP REST APIs |
| Service Discovery | Not needed | Orchestrating service routes requests |
| Scalability | Scale up (vertical) | Scale out (horizontal per service) |
| Complexity | Simpler | More complex |
| Development | Easier to debug | More complex to debug |
| Performance | Lower latency | Higher latency (network hops) |
| Fault Isolation | Single point of failure | Isolated failures per service |
| Technology | PySide6 + FastAPI | Flask + FastAPI + httpx |

### How Requests Flow

Selected Architecture - Getting Products:
1. User clicks something in the GUI
2. GUI calls a method directly on the Logic Interface (no HTTP)
3. Logic Interface makes an HTTP request to http://localhost:9000/products
4. Business Logic API handles the request
5. Business Logic calls the repository to get data
6. Repository queries the SQLite database
7. Data flows back through all the layers
8. GUI updates with the product data

Unselected Architecture - Getting Products:
1. User goes to /products in their browser
2. Presentation Service makes HTTP request to http://localhost:8002/products
3. Orchestrating Service gets the request
4. Orchestrating Service makes HTTP request to http://localhost:8005/inventory (async)
5. Inventory Service handles the request
6. Inventory Service calls its repository
7. Repository queries the SQLite database
8. Data flows back through all the HTTP layers
9. Web page renders with the product data

---

## 5. Rationale for Architecture Selection

### Why Layered Architecture Was Selected

The layered architecture was chosen as the primary architecture for several reasons:

1. It's simpler and easier to maintain:
   - Fewer moving parts means less to understand and fix
   - Clear separation between layers makes it easier to work with
   - Debugging is easier when everything is in one process
   - Deploying is simpler since it's just one thing

2. It performs better:
   - Direct method calls between Presentation and Logic Interface means no network overhead
   - One database means less connection overhead and better joins
   - Lower latency for user interactions
   - Everything is faster when you don't have to go over the network

3. It's faster to develop:
   - Less coordination between services means faster development
   - Testing is easier when everything is in one process
   - Deployment is just running one program

4. It fits desktop applications well:
   - Layered architecture works great for desktop apps
   - Native GUI feels better than a web interface
   - Direct method calls are the standard pattern for desktop apps

5. It uses resources efficiently:
   - One process uses less system resources
   - No network overhead for internal communication
   - Lower memory usage

Accepted trade-offs:
- It's harder to scale horizontally (you have to scale up, not out)
- If one part fails, the whole thing could fail (but good error handling mitigates this)
- The layers are more tightly coupled (but that's fine for a desktop app)

### Why Microservices Was Implemented

The microservices architecture was also implemented, even though it wasn't selected as the primary choice, because:

1. It scales better:
   - Each service can be scaled independently
   - You can scale horizontally per service based on load
   - Better use of resources

2. Services are independent:
   - Services can be developed, deployed, and updated separately
   - If one service fails, the others keep running
   - Each service could use different technology if needed

3. It's web-based:
   - You can access it from any device with a browser
   - No need to install client software
   - Easier to access remotely

4. It demonstrates microservices patterns:
   - Shows how to orchestrate services
   - Demonstrates service aggregation
   - Uses modern async communication

Accepted trade-offs:
- It's more complex (more services to manage)
- Network latency between services
- More complex deployment and monitoring
- Data consistency can be tricky across services

### Why Layered Architecture Was Selected

The layered architecture was selected as the primary choice because:

1. It matches the project requirements:
   - The system is for warehouse management with a desktop focus
   - Layered architecture performs better for desktop apps
   - Single deployment is simpler

2. Development timeline:
   - Layered architecture can be built and deployed faster
   - Fewer integration points means less complexity
   - Easier to get all features working

3. Performance needs:
   - Direct calls mean lower latency
   - One database enables efficient queries
   - Better user experience for desktop apps

4. Team size:
   - Smaller teams work better with simpler architecture
   - Less operational overhead
   - Easier to maintain and debug

5. Cost:
   - Lower infrastructure needs
   - Less operational complexity
   - One deployment target

The microservices architecture was also implemented to:
- Get real data comparing the two approaches
- Demonstrate understanding of both patterns
- Show the trade-offs between architectures
- Enable performance testing

---

## 6. What Changed from the Original Proposal

### Architecture Changes

1. Added Logic Interface Layer:
   - Original plan: Presentation would call Business Logic directly via HTTP
   - Final implementation: Added a Logic Interface Layer in between
   - Rationale: Better separation of concerns, allows for service abstraction, makes testing easier with mocks

2. Changed the ports:
   - Original plan: Selected architecture on ports 8000-8001
   - Final implementation: Moved selected to ports 9000-9001
   - Rationale: So both architectures can run at the same time for comparison

3. Database setup:
   - Selected: One shared database (as planned)
   - Unselected: Multiple databases, one per service (refined from the proposal)
   - Rationale: True microservices independence needs separate databases

4. Presentation layer technology:
   - Selected: PySide6 desktop GUI (as planned)
   - Unselected: Flask web UI (changed from planned desktop GUI)
   - Rationale: Web UI works better for microservices and is easier to access remotely

5. Service communication:
   - Selected: Direct calls + HTTP (as planned)
   - Unselected: All HTTP with async orchestration (enhanced from proposal)
   - Rationale: Async orchestration improves performance when aggregating from multiple services

### Feature Changes

1. Orders feature:
   - Selected: Fully implemented with status updates and inventory integration
   - Unselected: Removed (not core to the comparison)
   - Rationale: Focused on core inventory management for the architecture comparison

2. Accounting feature:
   - Selected: Implemented in Business Logic Layer
   - Unselected: Not implemented as separate microservice
   - Rationale: Accounting is integrated into Business Logic for the selected architecture

---

## 7. Design Decisions

### Selected Architecture Decisions

#### In-Process Procedure Calls

The decision was made to have the Presentation Layer call the Logic Interface directly (no HTTP) instead of using HTTP.

Rationale:
- Performance: No network overhead for internal communication
- Type safety: Direct method calls give compile-time type checking
- Simplicity: No need to serialize/deserialize for HTTP
- Standard pattern: This is how desktop apps usually work

Trade-off: The layers are more tightly coupled, but that's fine for a desktop app where both are in the same process.

#### Service Interface Pattern

Abstract base classes (ABCs) are used to define service contracts in the Logic Interface.

Rationale:
- Dependency inversion: Presentation depends on abstractions, not concrete implementations
- Testability: Easy to create mock implementations for testing
- Flexibility: Can swap implementations without changing presentation code
- Clear contracts: Interfaces document what's expected

#### Repository Pattern

The Repository pattern is used in the Business Logic Layer for data access.

Rationale:
- Separation of concerns: Business logic is separate from data access
- Testability: Repositories can be mocked for unit testing
- Database independence: Easy to swap database implementations
- Single responsibility: Services handle business rules, repositories handle data

#### Single Database

All features use a single SQLite database.

Rationale:
- Simplicity: Easier to manage and backup
- ACID transactions: Can do cross-feature transactions
- Data consistency: Single source of truth
- Performance: Efficient joins across related data

Trade-off: Less scalable, but fine for a desktop application.

### Unselected Architecture Decisions

#### Orchestrating Service

A central Orchestrating Service was added that routes requests to microservices.

Rationale:
- Service aggregation: Combines data from multiple services (like for the dashboard)
- Single entry point: Presentation only needs to know one service URL
- Resilience: Can implement retry logic and circuit breakers
- Service composition: Enables complex operations across services

#### Database Per Service

Each microservice has its own SQLite database.

Why:
- Service independence: Services can be deployed and scaled independently
- Data ownership: Each service owns its data
- Fault isolation: Database issues in one service don't affect others
- True microservices: Follows microservices best practices

Trade-off: Data consistency is trickier, but you get true service independence.

#### Async Communication

The Orchestrating Service uses async/await with httpx for concurrent service calls.

Why:
- Performance: Can make multiple service calls in parallel
- Efficiency: Better resource utilization
- Scalability: Handles concurrent requests better
- Modern pattern: Uses modern Python async patterns

#### Web-Based Presentation

The presentation layer was implemented as a Flask web app instead of a desktop GUI.

Rationale:
- Remote access: Can access from any device with a browser
- No installation: No client software needed
- Microservices alignment: Web services fit better with microservices
- Easier deployment: Can be deployed to cloud/server

Trade-off: Less native feel than desktop, but better for a distributed system.

### Decisions for Both Architectures

#### SQLite Database

Both architectures use SQLite.

Rationale:
- Simplicity: No separate database server needed
- Portability: Database file is easy to move around
- Development: Easy to set up and use
- Suitability: Good enough for warehouse inventory system scale

Trade-off: Less scalable than PostgreSQL or MySQL, but sufficient for this project.

#### FastAPI for APIs

Both architectures use FastAPI for REST API services.

Rationale:
- Performance: High performance async framework
- Type safety: Built-in Pydantic validation
- Documentation: Automatic OpenAPI/Swagger docs
- Modern: Uses modern Python async/await patterns

#### Pydantic Models

Both architectures use Pydantic for data validation and serialization.

Rationale:
- Type safety: Runtime type validation
- Data validation: Automatic validation of input/output
- Serialization: Easy JSON serialization/deserialization
- Documentation: Self-documenting models

---

## 8. Performance Testing

A performance testing script is included to compare both architectures:

```
# Compare both architectures
python performance_test.py --compare

# Test just one architecture
python performance_test.py --architecture selected
python performance_test.py --architecture unselected
```

The script measures response times for various endpoints and gives you statistics like mean, median, min, max, and percentiles. It's useful for getting real data on which architecture performs better for different operations.

---

## 9. Project Structure

Here's how the code is organized:

```
WarehouseInventory/
├── selected/              # Layered Architecture
│   ├── api/              # Business Logic Layer (FastAPI)
│   ├── presentation/     # Presentation Layer (PySide6 GUI)
│   ├── data/             # Data Layer (SQLite)
│   ├── core/              # Startup and initialization
│   └── main.py           # Entry point
│
├── unselected/           # Microservices Architecture
│   ├── presentation_service/    # Web UI (Flask)
│   ├── orchestrating_service/  # Orchestration (FastAPI)
│   ├── domain/                  # Microservices
│   │   ├── services/           # Business logic
│   │   ├── repositories/       # Data access + Flask APIs
│   │   └── models/             # Data models
│   └── start_all_services.py   # Entry point
│
├── performance_test.py   # Performance comparison script
└── README.md            # This file
```

---

## 10. Other Stuff That Might Help

### Design Patterns Used

- Dependency Injection: Services are injected into the presentation layer
- Repository Pattern: Data access is abstracted
- Service Layer Pattern: Business logic is encapsulated
- Interface Segregation: Separate interfaces for each service domain
- Factory Pattern: Services are created and configured
- Singleton Pattern: Database connections are managed

### Potential Future Enhancements

Some potential improvements for both architectures:
- Authentication and authorization
- WebSocket support for real-time updates
- Docker containerization
- Database migration system
- Comprehensive test suite
- API rate limiting
- Caching layer
- Load balancing for microservices
