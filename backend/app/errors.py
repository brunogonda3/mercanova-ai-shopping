"""Errores de negocio. La API los traduce a respuestas HTTP claras y el
asistente los recibe como resultado de las tools para explicárselos al usuario."""


class DomainError(Exception):
    code = "domain_error"
    http_status = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFound(DomainError):
    code = "not_found"
    http_status = 404


class InactiveProduct(DomainError):
    code = "inactive_product"
    http_status = 409


class InsufficientStock(DomainError):
    code = "insufficient_stock"
    http_status = 409


class InvalidQuantity(DomainError):
    code = "invalid_quantity"
    http_status = 422


class InvalidCheckout(DomainError):
    code = "invalid_checkout"
    http_status = 422
