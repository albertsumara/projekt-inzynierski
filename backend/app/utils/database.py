from sqlalchemy.exc import IntegrityError as SQLAlchemyIntegrityError


def violated_constraint(error: SQLAlchemyIntegrityError) -> str | None:
    """Name of the constraint or unique index that caused the error, if known."""
    constraint_name = getattr(
        getattr(error.orig, "diag", None), "constraint_name", None
    )
    return constraint_name if isinstance(constraint_name, str) else None


def raise_for_constraint(
    error: SQLAlchemyIntegrityError,
    constraints: dict[str, type[Exception]],
):
    constraint_name = violated_constraint(error)
    if constraint_name is not None:
        exception_class = constraints.get(constraint_name)
        if exception_class is not None:
            raise exception_class() from error
