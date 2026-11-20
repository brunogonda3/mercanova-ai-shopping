---
name: run-tests
description: Corre la suite de tests del backend y resume los resultados. Usar después de cualquier cambio en backend/ y antes de cada commit.
---

# Correr los tests

1. Desde la raíz del repo, correr los tests dentro del contenedor (mismo entorno que producción):
   `docker compose run --rm backend pytest -q`
   Si Docker no está disponible, correrlos local: `cd backend && pytest -q`.
2. Si algún test falla:
   - Mostrar el nombre del test, el error y el archivo/línea.
   - Explicar la causa probable antes de proponer un arreglo.
   - No modificar un test para que pase salvo que el test esté mal; en ese caso, explicarlo.
3. Terminar con un resumen: cantidad de tests que pasan y fallan, y qué componentes cubren
   (catálogo, carrito, checkout, órdenes, tools del asistente).
