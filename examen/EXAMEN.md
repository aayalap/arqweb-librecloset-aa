
# Primer Final de Arquitectura WEB — Variante C

## 1. Información general

- Estudiante: Angela Mabel Ayala Páez.
- Docente: Rodrigo Benítez.
- Proyecto: LibreCloset.
- Equipo original: Equipo 03.
- Variante asignada: C.
- Repositorio individual:
  https://github.com/aayalap/arqweb-librecloset-aa
- Rama de entrega: Primer-Final-CNA.
- Etiqueta de entrega: examen-final.
- Commit base del TP II:
  4da644fb6a08de3a8bad42b6c76556483bb0e80c

## 2. Objetivo

Incorporar autenticación y autorización para clientes
máquina mediante JWT, protegiendo las rutas del API
de los microservicios de LibreCloset.

La implementación contempla emisión de tokens,
validación de firma y expiración, autorización
mediante scopes, revocación, comportamiento
fail-closed y observabilidad.

El código fuente del monolito original no fue
modificado.

## 3. Adaptación de la Variante C

El enunciado utiliza como referencia los
microservicios search-svc, audit-svc y export-svc.

El proyecto LibreCloset, desarrollado durante
el TP II, cuenta con los siguientes servicios:

- calendar-svc.
- wear-stats-svc.
- weather-svc.

Por este motivo, los permisos se adaptaron a las
operaciones existentes, conservando los objetivos
de autenticación, autorización diferenciada y
mínimo privilegio de la Variante C.

| Scope | Operación |
|---|---|
| calendar:read | Consultar el calendario |
| stats:read | Consultar estadísticas de outfits |
| weather:read | Consultar el pronóstico meteorológico |
| auth:revoke | Revocar tokens JWT |

No se incorporaron operaciones de escritura de
negocio inexistentes únicamente para reproducir
los nombres de scopes del enunciado.


## 4. Arquitectura implementada

Se incorpora auth-svc, desarrollado con FastAPI,
como servicio responsable de la autenticación y
autorización de clientes máquina.

Nginx utiliza auth_request para consultar auth-svc
antes de reenviar una solicitud protegida.

### Distribución del despliegue

VM1:

- Monolito LibreCloset.
- Base de datos del monolito.
- Gateway Nginx con TLS.
- event-bridge.
- Promtail.

VM2:

- calendar-svc.
- wear-stats-svc.
- weather-svc.
- auth-svc.
- RabbitMQ.
- Almacenamientos de los microservicios.
- Componentes de observabilidad.

auth-svc dispone de almacenamiento SQLite
persistente para los clientes máquina y los
identificadores de tokens revocados.

### Documentación de diseño

- [ADR-011](adr/ADR-011-validacion-jwt.md)
- [Contrato OpenAPI](contratos/api-v2.openapi.yaml)
- [Diagrama de secuencia Mermaid](diagramas/secuencia-token-revocado.mmd)
- [Diagrama de secuencia PNG](diagramas/secuencia-token-revocado.png)

## 5. Requisitos funcionales

| ID | Implementación | Resultado de verificación |
|---|---|---|
| R1 | Emisión de JWT mediante client credentials, bcrypt, HS256 y expiración de 15 minutos | Pasa |
| R2 | Validación de JWT mediante Nginx y auth-svc. Respuestas 401 uniformes | Pasa |
| R3 | Política fail-closed, respuesta 503 y continuidad del monolito | Pasa |
| R4 | Autorización mediante scopes y revocación de JWT | Pasa |
| R5 | Métricas Prometheus y logs estructurados JSON | Pasa |

Los resultados corresponden a las pruebas
implementadas para la adaptación de LibreCloset.

## 6. Clientes máquina

| Cliente | Permisos |
|---|---|
| cliente-calendar | calendar:read |
| cliente-consulta | stats:read, weather:read |
| cliente-admin | calendar:read, stats:read, weather:read, auth:revoke |

Los secretos de los clientes se almacenan mediante
hash bcrypt.

Las credenciales reales y la clave de firma JWT
no forman parte de los archivos de entrega.

## 7. Operaciones del API público

| Método | Ruta | Scope requerido |
|---|---|---|
| POST | /v2/auth/token | No requiere JWT previo |
| POST | /v2/auth/revoke | auth:revoke |
| GET | /v2/calendar | calendar:read |
| GET | /v2/calendar/today | calendar:read |
| GET | /v2/stats/outfits/top | stats:read |
| GET | /v2/stats/outfits/{id} | stats:read |
| GET | /v2/weather | weather:read |

La emisión de tokens requiere credenciales
válidas de un cliente máquina.

Las rutas internas de validación, salud y métricas
no forman parte del API público protegido.

## 8. Reproducción de las pruebas

### Requisitos del entorno

- Git.
- Python 3.12.
- Docker Engine.
- Docker Compose v2.
- OpenSSL.
- GNU Make.
- Bash.

### Obtener el repositorio

```bash
git clone -b Primer-Final-CNA \
  https://github.com/aayalap/arqweb-librecloset-aa.git

cd arqweb-librecloset-aa
```

### Preparar las dependencias

```bash
python3 -m venv .venv-examen

source .venv-examen/bin/activate

python -m pip install -r examen/requirements-test.txt

python -m pip check
```

La instalación inicial de dependencias y la
descarga de imágenes Docker requieren acceso
a los registros correspondientes.

### Pruebas unitarias y de contrato

Desde la raíz del repositorio:

```bash
make examen-test PYTHON=python
```

Las pruebas utilizan una base SQLite temporal
y no dependen de los servicios desplegados
en las máquinas virtuales.

### Pruebas E2E

```bash
make examen-e2e PYTHON=python
```

El entorno E2E utiliza:

- auth-svc real.
- calendar-svc real.
- wear-stats-svc real.
- weather-svc real.
- Nginx con TLS.
- RabbitMQ.
- PostgreSQL.
- Redis.

Se utiliza un stub del monolito para comprobar
su disponibilidad durante la caída de auth-svc.

También se utiliza un proveedor meteorológico
local para evitar depender de Open-Meteo durante
las pruebas.

El entorno genera credenciales y certificados
temporales y utiliza un proyecto Docker Compose
independiente.

Al finalizar, elimina los contenedores, redes,
volúmenes y archivos temporales de dicho proyecto.

### Verificación de requisitos

Después de ejecutar ambas suites:

```bash
PYTHON=python bash examen/verificar.sh
```

El script genera resultados/verificacion.json
y devuelve un código de salida distinto de cero
si alguna comprobación requerida no es aprobada.

## 9. Resultados de pruebas automatizadas

| Suite | Pruebas | Aprobadas | Fallidas |
|---|---:|---:|---:|
| Unitarias y de contrato | 27 | 27 | 0 |
| E2E | 5 | 5 | 0 |
| Total | 32 | 32 | 0 |

### Pruebas obligatorias

| ID | Descripción | Resultado |
|---|---|---|
| T1 | Emisión de token y acceso con y sin JWT | Aprobado |
| T2 | Token expirado, manipulado y algoritmo none | Aprobado |
| T3 | Caída de auth-svc, respuesta 503 y continuidad del monolito | Aprobado |
| T4 | Scopes insuficientes y revocación de JWT | Aprobado |

Se incluyen comprobaciones adicionales para las
métricas y los logs estructurados de auth-svc.

## 10. Integración continua

El workflow se encuentra en:

.github/workflows/examen.yml

Se ejecuta automáticamente ante cada push
a la rama Primer-Final-CNA.

Realiza la instalación de dependencias,
ejecución de pruebas unitarias, ejecución de
pruebas E2E, verificación de requisitos y
publicación de reportes.

La primera ejecución exitosa corresponde al
commit 9daad1b y tuvo una duración de 1 min 44 s.

Los resultados se publican como artefacto:

resultados-examen

Archivos:

- unit.xml.
- e2e.xml.
- verificacion.json.

Los reportes generados localmente se excluyen
del seguimiento de Git.

## 11. Evidencias de ejecución en las VM

### Rendimiento

Se realizaron dos series de 100 solicitudes
HTTPS secuenciales hacia /v2/calendar.

| Escenario | Solicitudes exitosas | Latencia p95 |
|---|---:|---:|
| Sin JWT | 100/100 | 70,836 ms |
| Con JWT | 100/100 | 79,976 ms |

Diferencia observada: 9,140 ms.

Incremento relativo: 12,90 %.

Las series se realizaron en momentos diferentes
y con la verificación del certificado TLS
desactivada en ambas mediciones.

La diferencia observada no puede atribuirse
exclusivamente al mecanismo JWT.

### Fallo y recuperación

Se detuvo auth-svc y se realizaron comprobaciones
periódicas durante aproximadamente 62 segundos.

Se obtuvieron 28 muestras.

Las rutas protegidas devolvieron HTTP 503 y
el monolito continuó respondiendo HTTP 200.

No se observaron accesos exitosos a las rutas
protegidas durante la interrupción.

Después del inicio de auth-svc, se observó la
recuperación de las rutas en aproximadamente
13 segundos.

### Revocación

Se verificó que un cliente sin auth:revoke
no puede revocar tokens.

Un cliente administrador realizó la revocación
de un JWT previamente válido.

El acceso posterior con el mismo token fue
rechazado mediante HTTP 401.

El tiempo observado entre la solicitud de
revocación y la comprobación posterior fue
de aproximadamente 102 ms.

### Archivos de evidencia

- [Mediciones sin JWT](evidencias/EX-C-E1-baseline.csv)
- [Resumen sin JWT](evidencias/EX-C-E1-baseline-resumen.txt)
- [Mediciones con JWT](evidencias/EX-C-E1-jwt.csv)
- [Resumen con JWT](evidencias/EX-C-E1-jwt-resumen.txt)
- [Comparación p95](evidencias/EX-C-E1-comparacion-p95.txt)
- [Prueba fail-closed](evidencias/EX-C-E1-fail-closed.csv)
- [Resultado de revocación](evidencias/EX-C-E1-revocacion-resultado.txt)
- [Métricas auth-svc](evidencias/EX-C-E1-metricas-auth.txt)
- [Logs estructurados](evidencias/EX-C-E1-logs-auth.jsonl)

El conjunto completo de capturas, registros HTTPS,
resultados de pruebas y mediciones se encuentra en el
[índice de evidencias](evidencias/README.md).

## 12. Observabilidad

auth-svc expone las métricas:

- auth_requests_total{result}
- auth_tokens_issued_total

Los registros estructurados contienen los campos
client_id, jti, operation y result.

Cuando no existe una identidad verificable,
client_id y jti pueden ser nulos.

No se registra el JWT completo ni el secreto
del cliente en las decisiones normales de
autenticación.

Prometheus fue configurado para consultar las
métricas de auth-svc.

## 13. Limitaciones

- Los scopes se adaptan a los microservicios
  existentes de LibreCloset.
- Se utiliza una sola instancia de auth-svc.
- No existe caché de decisiones de autorización.
- La caída de auth-svc afecta la disponibilidad
  de las rutas protegidas.
- No se implementó limpieza automática de
  identificadores de tokens revocados.
- No se mantiene un registro histórico de todos
  los JWT emitidos.
- Los scopes controlan el acceso por operación,
  no el acceso individual a cada recurso.
- La protección depende de las restricciones
  de red que impiden el acceso directo desde
  redes no autorizadas.
- El entorno E2E utiliza un stub del monolito
  y del proveedor meteorológico externo.
- El entorno E2E utiliza una única instancia
  de weather-svc.
- Las pruebas E2E no verifican el procesamiento
  completo de los eventos de negocio.
- Las mediciones de rendimiento son secuenciales
  y no constituyen una prueba de alta concurrencia.
- Las métricas de autenticación contabilizan
  decisiones, por lo que una petición puede
  producir más de un registro.

## 14. Declaración de uso de IA

Se utilizó asistencia de inteligencia artificial
durante el desarrollo del examen.

El alcance de dicha asistencia se detalla en:

[USO-IA.md](USO-IA.md)
