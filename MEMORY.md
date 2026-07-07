# Sistema Multi-Agente de Reconciliación de Facturas (Lima Expresa)
## Memoria del Proyecto

Este documento condensa absolutamente todo el progreso, decisiones de diseño y arquitectura del Sistema Multi-Agente de Reconciliación de Facturas construido como un Proof-of-Concept (PoC) para Lima Expresa. Cualquier desarrollador o IA que retome este proyecto debe leer este archivo para entender el contexto completo.

---

## 1. Contexto y Problema a Resolver
Lima Expresa maneja cientos de proveedores. Procesar facturas manualmente contra las órdenes de compra (OC) es un cuello de botella.
Este proyecto automatiza la validación mediante un **Sistema Multi-Agente**, orquestando tres agentes impulsados por IA que imitan el flujo de trabajo de un equipo de Finanzas y Contabilidad.

---

## 2. Arquitectura y Tecnologías
- **Framework de Orquestación:** `strands-agents/harness-sdk`
- **Protocolo de Conectividad de Datos:** `MCP` (Model Context Protocol) usando transporte `stdio`.
- **Lenguaje:** Python 3.11+
- **Pruebas:** `pytest` con soporte asíncrono y simulación de fallos (55 casos de prueba E2E).

---

## 3. El Equipo de Agentes (Roles)

### A. ExtractorAgent (El Lector)
- **Función:** Toma facturas (en el PoC se usan textos o PDFs simulados) y extrae información estructurada: RUC del proveedor, número de orden de compra (referencia), email del proveedor, monto total y desglose de ítems.
- **Salida:** Un payload JSON estructurado listo para ser procesado.

### B. ValidatorAgent (El Analista)
- **Función:** Recibe los datos extraídos y se conecta al Mock ERP.
- **Herramienta (Tool-Use):** Se conecta vía **FastMCP stdio** a un servidor que simula el ERP de la empresa.
- **Lógica:** Compara el RUC, la existencia de la OC, y verifica de manera matemática que los montos facturados coincidan exactamente con la Orden de Compra almacenada. Tolerancia implementada para pequeñas discrepancias (ej. diferencias por centavos) o notas de crédito.

### C. ApproverAgent (El Tomador de Decisiones)
- **Función:** Evalúa el reporte generado por el Validador.
- **Acciones:** 
  - Si la factura cuadra: Emite una "Aprobación" para el pago.
  - Si hay discrepancias: Emite un "Rechazo/Alerta" y redacta automáticamente un borrador de correo para el proveedor explicando el error (ej. "El monto facturado de $500 excede los $450 acordados en la OC 1234").

---

## 4. Orquestación (Workflow Runner)
El flujo no es una simple cadena de texto. Utilizando el `harness-sdk`, el sistema enruta el estado de forma determinista:
1. `Extractor` → `Validator`
2. `Validator` → `Approver`
3. Fin de la ejecución.

---

## 5. El Mock ERP (erp_server.py)
Para simular el sistema de base de datos sin necesitar acceso real a SAP/Oracle, se construyó un servidor **FastMCP**.
- Se comunica por entrada/salida estándar (stdio) con el cliente MCP del `ValidatorAgent`.
- Utiliza una base de datos sincronizada en archivos (`erp_db.json` / `erp_status.json`). Se implementaron bucles de reintento (retry-loops) para evitar el bloqueo de archivos (File Locks) típicos en sistemas Windows bajo alta concurrencia de pruebas.

---

## 6. Pruebas y Validación (Test Suite)
El proyecto ha sido rigurosamente auditado y contiene **55 Casos de Prueba (E2E)** que aseguran su resiliencia. Se validan:
- **Rutas Felices:** Facturas perfectas.
- **Rutas de Discrepancia:** RUCs mal formados, cobros en exceso, referencias a OCs inexistentes.
- **Fallas del Sistema:** ¿Qué pasa si el servidor ERP simulado se cae temporalmente? El sistema captura los errores asíncronos (`ExceptionGroup`) limpiamente sin romperse.

---

## 7. Instrucciones para Desarrolladores Futuros
- **Entorno Virtual:** Asegúrate de activar `.venv`.
- **Dependencias:** `pip install -r requirements.txt` (Requiere `harness-sdk`, `mcp`, `fastapi`, `pydantic`).
- **Ejecutar Pruebas:** Corre `pytest tests/test_workflow.py` para validar la integridad completa del sistema antes de hacer push de nuevos cambios.
- **No omitir el Mock:** Si planeas conectar esto a SAP u Oracle real, simplemente reemplaza el servidor FastMCP simulado por un cliente MCP de base de datos real. El código de los Agentes no necesitará cambiar, comprobando el éxito de la arquitectura desacoplada.
