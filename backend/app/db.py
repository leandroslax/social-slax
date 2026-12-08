from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    pass


url = settings().db_url()
kwargs = {"check_same_thread": False} if str(url).startswith("sqlite") else {}
pool = (
    {}
    if str(url).startswith("sqlite")
    else {"pool_size": 3, "max_overflow": 2, "pool_timeout": 10}
)
engine = create_engine(url, pool_pre_ping=True, connect_args=kwargs, **pool)
RootSessionLocal = sessionmaker(engine, expire_on_commit=False)
_workspace_factories = {}
_workspace_lock = __import__("threading").RLock()


def SessionLocal(*args, **kwargs):
    from .accounts18.context import current_workspace

    context = current_workspace.get()
    if (
        not context
        or context.config
        is __import__("app.config", fromlist=["base_settings"]).base_settings()
    ):
        return RootSessionLocal(*args, **kwargs)
    with _workspace_lock:
        factory = _workspace_factories.get(context.id)
        if factory is None:
            cfg = context.config
            dburl = cfg.db_url()
            sqlite = str(dburl).startswith("sqlite")
            e = create_engine(
                dburl,
                pool_pre_ping=True,
                connect_args={"check_same_thread": False} if sqlite else {},
                **(
                    {}
                    if sqlite
                    else {"pool_size": 2, "max_overflow": 0, "pool_timeout": 10}
                ),
            )
            factory = sessionmaker(e, expire_on_commit=False)
            _workspace_factories[context.id] = factory
    return factory(*args, **kwargs)


def database():
    with SessionLocal() as session:
        yield session
