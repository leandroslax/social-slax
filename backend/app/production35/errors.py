"""Domain failures independent of database, providers and credentials."""


class ProductionError(ValueError):
    pass
