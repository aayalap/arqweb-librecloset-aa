
# Índice de evidencias — Variante C

Las evidencias corresponden a las pruebas realizadas
sobre LibreCloset en las máquinas virtuales y al
proceso de integración continua en GitHub Actions.

## 1. Infraestructura inicial

| Evidencia | Archivo |
|---|---|
| Estado inicial de la infraestructura | [01](capturas/EX-C-E1-01-infraestructura-inicial.png) |
| Calendar antes de incorporar JWT | [02](capturas/EX-C-E1-02-calendar-sin-jwt.png) |
| Stats antes de incorporar JWT | [03](capturas/EX-C-E1-03-stats-sin-jwt.png) |
| Weather antes de incorporar JWT | [04](capturas/EX-C-E1-04-weather-sin-jwt.png) |
| Disponibilidad inicial del monolito | [05](capturas/EX-C-E1-05-monolito-inicial.png) |
| Configuración del firewall | [09](capturas/EX-C-E1-09-firewall-vm2.png) |
| Disponibilidad del API después del firewall | [10](capturas/EX-C-E1-10-api-post-firewall.png) |

## 2. R1 — Emisión de JWT

| Evidencia | Archivo |
|---|---|
| Despliegue de auth-svc | [11](capturas/EX-C-E1-11-auth-svc-despliegue.png) |
| Clientes máquina y bcrypt | [12](capturas/EX-C-E1-12-clientes-maquina-bcrypt.png) |
| Emisión de JWT y claims | [13-1](capturas/EX-C-E1-13-emision-jwt-claims-1.png) |
| Verificación de claims | [13-2](capturas/EX-C-E1-13-emision-jwt-claims-2.png) |
| Credenciales inválidas | [14](capturas/EX-C-E1-14-credenciales-invalidas.png) |
| Verificación de firma JWT | [15](capturas/EX-C-E1-15-verificacion-firma-jwt.png) |
| Emisión mediante HTTPS | [18](capturas/EX-C-E1-18-emision-jwt-https.png) |

## 3. R2 — Validación de JWT

| Evidencia | Archivo |
|---|---|
| Configuración y recarga de Nginx | [16](capturas/EX-C-E1-16-nginx-validacion-recarga.png) |
| API sin JWT: HTTP 401 | [17](capturas/EX-C-E1-17-api-sin-jwt-401.png) |
| Calendar y Stats con JWT válido | [19a](capturas/EX-C-E1-19a-calendar-stats-jwt-valido.png) |
| Weather con JWT válido | [19b](capturas/EX-C-E1-19b-weather-jwt-valido.png) |
| JWT expirado | [20](capturas/EX-C-E1-20-jwt-expirado-401.png) |
| JWT manipulado | [21](capturas/EX-C-E1-21-jwt-manipulado-401.png) |
| Algoritmo none | [22](capturas/EX-C-E1-22-jwt-alg-none-401.png) |
| Protección de rutas v2 | [23a](capturas/EX-C-E1-23a-proteccion-rutas-v2.png) |
| Protección de rutas adicionales | [23b](capturas/EX-C-E1-23b-proteccion-rutas-v2.png) |

## 4. R3 — Política fail-closed

| Evidencia | Archivo |
|---|---|
| Caída de auth-svc | [24](capturas/EX-C-E1-24-fail-closed-caida.png) |
| Recuperación del servicio | [25](capturas/EX-C-E1-25-fail-closed-recuperacion.png) |
| Respuesta JSON durante la caída | [26](capturas/EX-C-E1-26-fail-closed-respuesta-json.png) |

Registro de la prueba:

- [Mediciones durante la caída y recuperación](EX-C-E1-fail-closed.csv)

La prueba manual registró 28 muestras durante
aproximadamente 62 segundos de interrupción.
Las rutas protegidas devolvieron HTTP 503 y
el monolito permaneció disponible.

## 5. R4 — Scopes y revocación

| Evidencia | Archivo |
|---|---|
| Calendar con scope permitido | [27](capturas/EX-C-E1-27-calendar-scope-permitido.png) |
| Calendar con scope insuficiente | [28](capturas/EX-C-E1-28-calendar-scope-insuficiente.png) |
| Consulta de estadísticas autorizada | [29a](capturas/EX-C-E1-29a-consulta-stats-permitido.png) |
| Consulta meteorológica autorizada | [29b](capturas/EX-C-E1-29b-consulta-weather-permitido.png) |
| Cliente Consulta con scope insuficiente | [30](capturas/EX-C-E1-30-consulta-scope-insuficiente.png) |
| Matriz de autorización de clientes | [30b](capturas/EX-C-E1-30b-matriz-autorizacion-clientes.png) |
| Revocación sin permiso | [30c](capturas/EX-C-E1-30c-revocacion-sin-permiso-403.png) |
| Revocación autorizada | [31](capturas/EX-C-E1-31-revocacion-jwt-exitosa.png) |
| Rechazo del JWT revocado y tiempo | [32](capturas/EX-C-E1-32-jwt-revocado-401-tiempo.png) |

- [Resultado de la prueba de revocación](EX-C-E1-revocacion-resultado.txt)

El rechazo del JWT revocado fue comprobado en
aproximadamente 102 ms en la prueba de tiempo.

## 6. R5 — Métricas y logs

| Evidencia | Archivo |
|---|---|
| Métricas de auth-svc | [33](capturas/EX-C-E1-33-metricas-auth-svc.png) |
| Logs de autenticación exitosa | [34](capturas/EX-C-E1-34-logs-json-autenticacion-exitosa.png) |
| Logs de autenticación rechazada | [35](capturas/EX-C-E1-35-logs-json-autenticacion-rechazada.png) |
| Logs de revocación | [36](capturas/EX-C-E1-36-logs-json-revocacion.png) |
| Disponibilidad en Prometheus | [37](capturas/EX-C-E1-37-prometheus-auth-svc-up.png) |
| Métrica auth_requests_total | [38a](capturas/EX-C-E1-38a-prometheus-auth-requests.png) |
| Métrica auth_tokens_issued_total | [38b](capturas/EX-C-E1-38b-prometheus-tokens-issued.png) |
| Validación de logs JSON | [39](capturas/EX-C-E1-39-validacion-logs-json.png) |

Archivos complementarios:

- [Logs estructurados](EX-C-E1-logs-auth.jsonl)
- [Métricas de autenticación](EX-C-E1-metricas-auth.txt)
- [Correlación de clientes y jti](EX-C-E1-correlacion-auth.jsonl)

## 7. Solicitudes HTTPS consolidadas

- [Registro de las 15 solicitudes HTTPS](EX-C-E1-solicitudes-https.txt)
- [Registros de autenticación asociados](EX-C-E1-correlacion-auth.jsonl)

Las solicitudes se realizaron utilizando curl -i
y verificando el certificado mediante --cacert.

| Código HTTP | Cantidad |
|---|---:|
| 200 | 8 |
| 401 | 2 |
| 403 | 3 |
| 503 | 2 |
| Total | 15 |

Todas las respuestas coincidieron con los
resultados esperados.

Los identificadores client_id y jti registrados
en las solicitudes proceden de los tokens
utilizados por los clientes.

Se contrastaron con los logs reales de auth-svc,
obteniendo 17 decisiones asociadas:

- 13 success.
- 3 insufficient_scope.
- 1 revoked.

La correlación se realiza por jti, cliente,
operación y fecha. No constituye una asociación
individual por request_id.

Durante la caída de auth-svc no existe una
decisión de validación del servidor.
Los identificadores correspondientes a esas
solicitudes representan los datos del solicitante.

## 8. Comparación de rendimiento

| Evidencia | Archivo |
|---|---|
| 100 solicitudes sin JWT | [06](capturas/EX-C-E1-06-peticiones-sin-jwt.png) |
| Latencia p95 sin JWT | [07](capturas/EX-C-E1-07-latencia-p95-sin-jwt.png) |
| 100 solicitudes con JWT | [40](capturas/EX-C-E1-40-medicion-con-jwt.png) |
| Comparación p95 | [41](capturas/EX-C-E1-41-comparacion-p95.png) |

| Escenario | p95 |
|---|---:|
| Sin JWT | 70,836 ms |
| Con JWT | 79,976 ms |
| Diferencia | 9,140 ms |
| Incremento relativo | 12,90 % |

Archivos de medición:

- [Datos sin JWT](EX-C-E1-baseline.csv)
- [Resumen sin JWT](EX-C-E1-baseline-resumen.txt)
- [Datos con JWT](EX-C-E1-jwt.csv)
- [Resumen con JWT](EX-C-E1-jwt-resumen.txt)
- [Comparación de rendimiento](EX-C-E1-comparacion-p95.txt)

Las mediciones son secuenciales y se realizaron
en momentos diferentes, por lo que la diferencia
no puede atribuirse exclusivamente al JWT.

## 9. Pruebas automatizadas

| Evidencia | Archivo |
|---|---|
| Ejecución de pruebas unitarias | [42a](capturas/EX-C-E1-42a-pruebas-unitarias.png) |
| Resultado de pytest | [42b](capturas/EX-C-E1-42b-resultado-pytest.png) |
| Reporte JUnit unitario | [43](capturas/EX-C-E1-43-reporte-junit-xml.png) |
| Entorno E2E | [44](capturas/EX-C-E1-44-entorno-e2e.png) |
| Resultado de pruebas E2E | [45](capturas/EX-C-E1-45-pruebas-e2e.png) |
| Reporte JUnit E2E | [46](capturas/EX-C-E1-46-junit-e2e.png) |
| Limpieza del entorno E2E | [47](capturas/EX-C-E1-47-limpieza-entorno-e2e.png) |
| Verificación de R1 a R5 | [48](capturas/EX-C-E1-48-verificacion-requisitos.png) |

Resultado: 27 pruebas unitarias y de contrato
y 5 pruebas E2E aprobadas.

## 10. GitHub Actions

| Evidencia | Archivo |
|---|---|
| Workflow exitoso | [CI-01](capturas/EX-C-CI-01-workflow-exitoso.png) |
| Pasos del pipeline | [CI-02](capturas/EX-C-CI-02-pasos-pipeline.png) |
| Artefacto resultados-examen | [CI-03](capturas/EX-C-CI-03-artefacto-resultados.png) |
| Contenido del artefacto | [CI-04](capturas/EX-C-CI-04-contenido-artefacto.png) |

Los reportes XML y JSON se generan y publican
automáticamente mediante GitHub Actions.

## 11. Diseño arquitectónico

| Evidencia | Archivo |
|---|---|
| Operaciones del contrato OpenAPI | [DIS-01](capturas/EX-C-DIS-01-openapi-endpoints.png) |
| Esquema de seguridad y scopes | [DIS-02](capturas/EX-C-DIS-02-openapi-seguridad.png) |

Documentación de diseño:

- [ADR-011](../adr/ADR-011-validacion-jwt.md)
- [Contrato OpenAPI](../contratos/api-v2.openapi.yaml)
- [Diagrama Mermaid](../diagramas/secuencia-token-revocado.mmd)
- [Diagrama PNG](../diagramas/secuencia-token-revocado.png)

## 12. Incidentes

### Error HTTP 500 durante la integración de Nginx

Durante la incorporación de auth_request se
detectó una inconsistencia entre la configuración
principal de Nginx y los archivos de rutas.

Se corrigió mediante la actualización de la
configuración principal, su validación y recarga.

- [Captura del incidente](capturas/EX-C-INC-01-nginx-auth-error-500.png)

### Reglas del firewall después del reinicio

Después de reiniciar las máquinas virtuales,
se detectó que las reglas del firewall utilizaban
los nombres de interfaces del entorno anterior.

Se corrigieron las reglas activas y el archivo
/etc/ufw/after.rules, adaptándolos a VMware.

Se comprobó desde Windows que los puertos
8001, 8002 y 8003 no eran accesibles directamente.

La persistencia efectiva de la corrección queda
pendiente de comprobar en un próximo reinicio.
