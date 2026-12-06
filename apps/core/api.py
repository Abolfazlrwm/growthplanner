"""Shared helpers for the owner-scoped REST API."""


def request_user(serializer):
    """The authenticated user from a serializer's context, or None.

    Schema generation (drf-spectacular) instantiates serializers with an anonymous
    request, so callers must not assume an authenticated user is present.
    """
    request = serializer.context.get("request")
    user = getattr(request, "user", None)
    return user if user is not None and user.is_authenticated else None


def scope_related_queryset(field, queryset, user):
    """Limit a (many-)related field's choices to the user's own rows.

    Without this, a foreign id answers "belongs to another user" while a missing id
    answers "does not exist", which lets a client probe other accounts' ids.
    """
    target = getattr(field, "child_relation", field)
    target.queryset = queryset.filter(user=user) if user is not None else queryset.none()
