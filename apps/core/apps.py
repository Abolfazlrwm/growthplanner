from django.apps import AppConfig
from django.db.models.signals import post_migrate


def create_cache_tables(sender, using="default", verbosity=1, **kwargs):
    """`migrate` also creates database cache tables (the shared sign-in throttle needs one)."""
    from django.core.management import call_command

    call_command("createcachetable", database=using, verbosity=0)


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    verbose_name = "هسته"

    def ready(self):
        post_migrate.connect(create_cache_tables, sender=self, dispatch_uid="core.create_cache_tables")
