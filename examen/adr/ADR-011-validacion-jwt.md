
# ADR-011 — Dónde se valida el token JWT

## Estado

Aceptado e implementado.

## Fecha

01/12/2026.

## Contexto

En el despliegue original de LibreCloset, las rutas
del API bajo /v2/ podían ser consumidas sin un
mecanismo centralizado de autenticación y autorización
para clientes máquina.

La Variante C del Primer Final requiere incorporar
un servicio de autenticación que emita tokens JWT,
controle los permisos mediante scopes y permita
la revocación de tokens.

La solución debe proteger los microservicios sin
modificar el código fuente del monolito y garantizar
que una caída del servicio de autenticación no permita
el acceso a las rutas protegidas.

LibreCloset cuenta con los siguientes microservicios:

- calendar-svc: consultas del calendario de outfits.
- wear-stats-svc: estadísticas de uso de outfits.
- weather-svc: consultas meteorológicas.

El gateway Nginx con TLS constituye el punto de
entrada al API de los microservicios.

## Alternativas consideradas

### Alternativa 1: validación centralizada en el gateway

Utilizar la directiva auth_request de Nginx para
realizar una subpetición HTTP interna hacia auth-svc
antes de reenviar la petición al microservicio
correspondiente.

auth-svc verifica la firma, la expiración, las
reclamaciones del JWT, el scope requerido y el estado
de revocación del token.

Ventajas:

- Centraliza la autenticación y autorización.
- Evita duplicar la lógica de seguridad.
- Permite incorporar nuevos microservicios sin
  implementar nuevamente la validación de JWT.
- Facilita aplicar respuestas de error uniformes.
- Permite consultar el estado de revocación en cada
  solicitud.

Desventajas:

- Introduce una subpetición HTTP adicional.
- Genera dependencia del gateway respecto a auth-svc.
- Una caída de auth-svc afecta la disponibilidad de
  las rutas protegidas.
- Requiere impedir el acceso directo a los
  microservicios desde redes no autorizadas.

### Alternativa 2: validación en cada microservicio

Implementar la validación de JWT y scopes dentro
de cada microservicio.

Ventajas:

- La validación local de la firma puede reducir
  la latencia de cada petición.
- Cada microservicio puede aplicar sus propios
  controles de autorización.
- La validación criptográfica local podría continuar
  durante una caída del emisor de tokens.

Desventajas:

- Duplica la lógica de autenticación y autorización.
- Requiere modificar los microservicios existentes.
- Aumenta el acoplamiento con las bibliotecas y
  mecanismos de seguridad.
- Dificulta mantener respuestas de error uniformes.
- Requiere distribuir información de revocación o
  consultar un servicio centralizado para garantizar
  el rechazo de tokens revocados.

Esta alternativa no fue seleccionada debido al
mayor costo de integración y mantenimiento, y a la
necesidad de garantizar una política fail-closed
consistente.

## Decisión

Se selecciona la validación centralizada en el
gateway Nginx mediante auth_request.

Se incorpora auth-svc, desarrollado con FastAPI,
como responsable de la emisión, validación y
revocación de tokens JWT.

El gateway realiza una subpetición interna hacia
/internal/validate, enviando el encabezado
Authorization y el scope requerido por la ruta.

La validación se realiza antes de enviar la petición
al microservicio de negocio.

La ruta /v2/auth/token constituye la excepción
pública al mecanismo de validación JWT, dado que
permite obtener el token mediante client credentials.

## Emisión y almacenamiento

auth-svc utiliza SQLite como almacén propio para
los clientes máquina y los identificadores de
tokens revocados.

Los secretos de los clientes se almacenan mediante
hash bcrypt y no en texto plano.

Los tokens JWT se firman mediante HS256, utilizando
una clave de firma configurada mediante una variable
de entorno.

Cada token tiene una vigencia de 900 segundos
(15 minutos) e incluye:

- sub: identificador del cliente.
- scope: permisos asignados.
- iat: instante de emisión.
- exp: instante de expiración.
- jti: identificador único del token.

## Adaptación de scopes a LibreCloset

El enunciado de la Variante C utiliza como referencia
los servicios search-svc, audit-svc y export-svc.

Debido a que LibreCloset implementa servicios
diferentes en el TP II, se adaptan los scopes a
las operaciones existentes del sistema:

| Scope | Operaciones autorizadas |
|---|---|
| calendar:read | Consultar el calendario de outfits |
| stats:read | Consultar estadísticas de uso |
| weather:read | Consultar el pronóstico meteorológico |
| auth:revoke | Revocar tokens JWT |

Se conserva el objetivo de autorización de mínimo
privilegio mediante permisos diferenciados.

No se incorporan operaciones de escritura de negocio
inexistentes únicamente para reproducir los nombres
de scopes del enunciado.

Los clientes máquina utilizados son:

| Cliente | Scopes |
|---|---|
| cliente-calendar | calendar:read |
| cliente-consulta | stats:read, weather:read |
| cliente-admin | calendar:read, stats:read, weather:read, auth:revoke |

El permiso auth:revoke se reserva al cliente
administrador.

## Comportamiento ante fallos

Se adopta una política fail-closed.

| Condición | Respuesta HTTP |
|---|---|
| JWT válido y scope suficiente | Se reenvía al microservicio |
| JWT ausente | 401 |
| JWT expirado | 401 |
| Firma inválida | 401 |
| Algoritmo none | 401 |
| JWT revocado | 401 |
| Scope insuficiente | 403 |
| auth-svc no disponible | 503 |

Las respuestas de autenticación y autorización
utilizan formato JSON.

Las respuestas 401 de las rutas protegidas incluyen
el encabezado WWW-Authenticate: Bearer.

Si auth-svc deja de responder, Nginx rechaza las
peticiones protegidas en lugar de permitir su
reenvío hacia los microservicios.

El monolito permanece independiente del mecanismo
de autenticación incorporado para /v2/.

## Revocación y política de caché

No se utiliza caché para las decisiones de
autenticación y autorización.

Cada petición protegida consulta auth-svc, que
verifica si el identificador jti del token se
encuentra registrado como revocado.

La ausencia de caché evita utilizar decisiones
de autorización anteriores después de una
revocación y permite mantener la política
fail-closed ante una caída del servicio.

Como contrapartida, todas las peticiones protegidas
introducen una consulta adicional hacia auth-svc.

En las pruebas manuales, el rechazo del token
revocado se observó en aproximadamente 102 ms,
incluyendo la solicitud de revocación y la
comprobación posterior.

Este resultado se encuentra dentro del límite
de cinco segundos establecido en el examen.

## Impacto sobre la latencia

Se realizaron dos series de 100 solicitudes HTTPS
secuenciales sobre la ruta /v2/calendar.

| Escenario | Latencia p95 |
|---|---:|
| Sin validación JWT | 70,836 ms |
| Con validación JWT | 79,976 ms |

La diferencia observada fue de 9,140 ms,
equivalente a un incremento del 12,90 %.

Las dos series obtuvieron 100 respuestas HTTP 200.

Las mediciones se realizaron en momentos diferentes
y con la verificación del certificado TLS desactivada
en ambas series. Por tanto, la diferencia observada
no puede atribuirse exclusivamente al mecanismo JWT.

Se acepta el costo adicional observado debido a
los beneficios de seguridad y control centralizado.

## Impacto sobre el acoplamiento

El gateway depende de auth-svc para autorizar las
peticiones protegidas.

Los microservicios Calendar, Stats y Weather no
necesitan incorporar bibliotecas JWT ni conocer
la clave de firma utilizada por auth-svc.

La emisión, validación, revocación y administración
de los clientes quedan encapsuladas dentro del
servicio de autenticación.

El código fuente del monolito no se modifica.

## Observabilidad

auth-svc incorpora las métricas Prometheus:

- auth_requests_total{result}
- auth_tokens_issued_total

Se generan logs estructurados en formato JSON con
los campos client_id, jti, operation y result.

Cuando no existe una identidad verificable, los
identificadores correspondientes pueden ser nulos.

Las decisiones de revocación incluyen el
identificador del cliente administrador y el jti
del token objeto de la revocación.

No se registra el token JWT completo ni el secreto
del cliente en las decisiones normales de
autenticación.

## Consecuencias y limitaciones

- auth-svc constituye una dependencia adicional
  para la disponibilidad de las rutas protegidas.
- Se utiliza una única instancia de auth-svc.
- La validación no utiliza caché.
- SQLite simplifica el almacenamiento, pero puede
  limitar el escalado horizontal del servicio.
- No se implementa una limpieza automática del
  registro de identificadores revocados.
- La revocación permite registrar un jti mediante
  un cliente autorizado, sin comprobar previamente
  un registro histórico de todos los tokens emitidos.
- La protección depende de que el tráfico externo
  hacia los microservicios pase por el gateway y de
  que se mantengan las restricciones de red.
- Los scopes se adaptaron a las funcionalidades
  reales de LibreCloset. Esta adaptación constituye
  una decisión del examen individual.

## Verificación

La decisión arquitectónica se verifica mediante:

- Pruebas unitarias y de contrato de auth-svc.
- Pruebas E2E con Nginx y los microservicios reales.
- Comprobación de caída y recuperación de auth-svc.
- Verificación de scopes y revocación.
- Comprobación de métricas y logs.
- Medición comparativa de latencia p95.
- Ejecución automatizada mediante GitHub Actions.

## Referencias

- Enunciado del Primer Final de Arquitectura WEB,
  Variante C.
- cna/services/auth-svc/
- cna/deploy/vm1/nginx/api-librecloset
- cna/deploy/vm1/nginx/api-routes/
- cna/deploy/vm2/docker-compose.yml
- examen/tests/
- examen/evidencias/
- .github/workflows/examen.yml
