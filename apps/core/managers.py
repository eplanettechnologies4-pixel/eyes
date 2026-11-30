from django.db import models


class ActiveQuerySet(models.QuerySet):
    def alive(self):
        return self.filter(is_deleted=False)

    def for_clinic(self, clinic):
        if clinic is None:
            return self.none()
        return self.filter(clinic=clinic, is_deleted=False)


class ActiveManager(models.Manager):
    def get_queryset(self):
        return ActiveQuerySet(self.model, using=self._db).filter(is_deleted=False)

    def for_clinic(self, clinic):
        return self.get_queryset().for_clinic(clinic)


class AllObjectsManager(models.Manager):
    def get_queryset(self):
        return ActiveQuerySet(self.model, using=self._db)
