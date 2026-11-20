---
name: code-review
description: Revisa los cambios pendientes contra las reglas de AGENTS.md antes de un commit. Usar cuando se pida revisar código o antes de subir cambios.
---

# Revisión de código

1. Ver los cambios: `git diff` (y `git diff --staged`).
2. Revisar cada cambio contra esta lista y reportar solo los problemas encontrados:
   - **Fuente de verdad:** ¿algún precio, stock o total se calcula fuera de `app/services/`?
   - **No invención:** ¿el asistente puede afirmar datos que no vienen de una tool?
   - **Acciones sensibles:** ¿hay algún camino para confirmar una compra sin `confirmed=true` desde el usuario?
   - **Consistencia:** ¿las escrituras en varias tablas usan `transaction()`?
   - **Errores:** ¿los casos límite (sin stock, producto inexistente, inactivo, cantidad inválida) devuelven un mensaje claro?
   - **Secretos:** ¿hay API keys o credenciales en el código?
   - **Tests:** ¿el cambio tiene su test?
3. Para cada problema: archivo y línea, por qué es un problema y una sugerencia concreta.
4. Si no hay problemas, decirlo explícitamente.
