from typing import List, Tuple
from rest_framework import status
from rest_framework.response import Response


class ProtectedDeleteMixin:
    """
    Prevents deletion of a parent/master record when any downstream child
    records are still linked. Views define:
        protected_relations = [
            ("employees", "employee(s)"),
            ("sub_departments", "sub-department(s)"),
        ]
    """

    protected_relations: List[Tuple[str, str]] = []

    def get_downstream_blockers(self, instance) -> List[str]:
        blockers = []
        for attr, label in self.protected_relations:
            manager = getattr(instance, attr, None)
            if manager is None:
                continue
            count = manager.count() if hasattr(manager, "count") else len(manager)
            if count > 0:
                blockers.append(f"{count} {label}")
        return blockers

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        blockers = self.get_downstream_blockers(instance)
        if blockers:
            joined = ", ".join(blockers)
            model_name = instance._meta.verbose_name.title()
            return Response(
                {
                    "success": False,
                    "error": {
                        "status_code": status.HTTP_400_BAD_REQUEST,
                        "message": (
                            f"Cannot delete {model_name} '{instance}': still referenced by {joined}. "
                            "Please delink all child items first."
                        ),
                        "details": {"downstream_references": blockers},
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)
