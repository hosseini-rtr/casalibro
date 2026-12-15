"""Central SQLAlchemy model registry.

Importing this module has the side effect of defining every ORM model, which
registers each table on ``Base.metadata``.

Always import this module *before*:

* calling ``Base.metadata.create_all()``
* running Alembic autogenerate (see ``alembic/env.py``)

Importing a single ``app.<domain>.db_models`` module is not enough: models use
string-based relationships across packages (``"BookDB"``, ``"UserBookDB"``,
...), and those names can only be resolved once every module has been imported.
"""

from app.users.db_models import AuthProvider, AuthorDB, PublisherDB, UserDB
from app.books.db_models import BookDB
from app.library.db_models import UserBookDB

__all__ = [
    "AuthProvider",
    "AuthorDB",
    "PublisherDB",
    "UserDB",
    "BookDB",
    "UserBookDB",
]
