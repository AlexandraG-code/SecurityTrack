"""Ошибки бизнес-логики. В HTTP-ответы они превращаются в слое API."""


class ServiceError(Exception):
    pass


class EmailAlreadyRegistered(ServiceError):
    pass


class InvalidCredentials(ServiceError):
    pass


class TaskNotFound(ServiceError):
    pass


class TaskOwnerForbidden(ServiceError):
    pass


class UserNotFound(ServiceError):
    pass


class OwnRoleChange(ServiceError):
    pass
