"""Punto de entrada de ejemplo del proyecto."""


def greet(name: str) -> str:
    """Devuelve un saludo para ``name``."""
    return f"Hola, {name}!"


def main() -> None:
    """Ejecuta el programa de ejemplo."""
    print(greet("mundo"))


if __name__ == "__main__":
    main()
