# Architecture Overview

## High-level diagram

```
                +---------------------+
                |       Clients       |
                |  (Web / CLI / API)  |
                +----------+----------+
                           |
                           v
                +---------------------+
                |     FastAPI App     |
                |   (hexstrike.api)   |
                +----+----------+-----+
                     |          |
        +------------+          +------------+
        |                                  |
        v                                  v
+---------------+                +-------------------+
|  Agent Layer  |  <-----------> |   Tool Registry   |
| (orchestrator)|                |   (sandboxed)     |
+-------+-------+                +---------+---------+
