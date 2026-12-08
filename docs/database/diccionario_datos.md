# Diccionario de datos — AdventureWorks en PostgreSQL

> **Fuente de verdad estructural.** Cualquier consulta, selector o modelo `managed = False`
> se confirma aquí antes de escribirse (`AGENTS.md`). Este documento describe sólo las
> tablas originales de AdventureWorks; las tablas propias del sistema viven en el esquema
> `app` y se documentan en `docs/database/extension_app.md` (H05).

## 1. Origen y versión

| Aspecto | Valor |
|---|---|
| Conjunto de datos | AdventureWorks 2014 OLTP (5 esquemas originales) |
| Procedencia | Port a PostgreSQL de Lorin Thwaits; instantánea `morenoh149/postgresDBSamples` en el commit `2bdc9539762092912655e1b82b7433d3151389dc` |
| Artefacto en el repositorio | `database/adventureworks/adventureworks.dump` (formato `pg_dump -Fc`, 18.4 MB) |
| Carga | Automática al crear el volumen (`database/scripts/init/01_adventureworks.sh`) |
| Motor verificado | PostgreSQL 16.16 + pgvector 0.8.7 |
| Esquemas | `person` (13 tablas), `humanresources` (6), `production` (25), `purchasing` (5), `sales` (19) |
| Objetos | 68 tablas, 19 vistas, 90 claves foráneas, 88 restricciones `CHECK`, 1 `UNIQUE` |
| Tamaño de la base | ≈ 116 MB |
| Usuario de lectura | `aw_reader` (sólo `SELECT`, `default_transaction_read_only = on`) |

El detalle de cómo se generó y cómo se regenera el dump está en
`database/adventureworks/README.md`.

## 2. Convenciones del port

- **Identificadores en minúsculas y sin comillas.** El SQL Server original usa `Person.Address`;
  en PostgreSQL los objetos son `person.address`. Las consultas se escriben sin comillas para
  que el plegado a minúsculas siga funcionando (`SELECT * FROM person.address`).
- **Una sola base.** AdventureWorks y el esquema `app` conviven en la base `inventory`; no hay
  un servidor aparte. La separación se garantiza por permisos: `app_user` escribe en `app` y
  `aw_reader` sólo lee los cinco esquemas originales.
- **Sin `INSTEAD OF` triggers ni escrituras.** Las tablas son de sólo lectura para la aplicación.
- Los alias de conveniencia del port (`pe`, `hr`, `pr`, `pu`, `sa`) **no** se cargaron: contenían
  vistas con una columna `id` añadida que no existen en AdventureWorks.

### 2.1 Equivalencias de tipos respecto a SQL Server

| SQL Server | PostgreSQL en este dump | Nota |
|---|---|---|
| `nvarchar(n)` | `character varying(n)` | Longitud en caracteres, no bytes |
| `datetime` | `timestamp without time zone` | Valores UTC-naive; el backend los trata como UTC (`USE_TZ`) |
| `money` | `numeric` | Sin decimales fijos; conservar como `DecimalField` |
| `bit` | `boolean` | |
| `varbinary(max)` | `bytea` | Fotos y documentos; no se usan en consultas de negocio |
| `uniqueidentifier` | `uuid` | `rowguid` |
| `xml`, `geography` | `character varying` | Convertidos a texto por el port; no consultar como XML |

Todas las tablas incluyen `rowguid` y `modifieddate`; son columnas técnicas del origen y no
describen el negocio.

## 3. Cobertura temporal y volumetría

| Dato | Rango | Filas |
|---|---|---|
| Ventas (`sales.salesorderheader`) | 2011-05-31 → 2014-06-30 | 31 465 |
| Líneas de venta (`sales.salesorderdetail`) | mismo periodo | 121 317 |
| Órdenes de compra (`purchasing.purchaseorderheader`) | 2011-04-16 → 2014-09-22 | 4 012 |
| Transacciones de producción (`production.transactionhistory`) | 2013-07-31 → 2014-08-03 | 113 443 |
| Productos (`production.product`) | — | 504 (98 descontinuados) |
| Existencias (`production.productinventory`) | — | 1 069 filas: 432 productos en 14 ubicaciones |

Los pronósticos y los cálculos de cobertura deben usar el periodo real disponible: el último
trimestre completo es **2014-04-01 → 2014-06-30**.

## 4. Limitaciones que afectan al negocio

1. **No hay un kardex con saldo, pero sí un libro de transacciones.**
   `production.transactionhistory` registra el efecto en inventario de ventas (`S`), compras
   (`P`) y órdenes de trabajo (`W`), con `quantity` **siempre positiva**: la dirección se deduce
   del tipo (`S` = salida, `P` y `W` = entrada). No incluye ubicación ni saldo acumulado, y su
   rango es 2013-07-31 → 2014-08-03. El endpoint `/api/movements/` (H08/H12) debe derivar la
   dirección y declarar que no hay ubicación en la transacción.
2. **No hay fechas de caducidad.** Los lotes son una extensión del sistema (`app_lote`, H05).
   Nunca se debe inferir una caducidad a partir de AdventureWorks.
3. **`production.productinventory` es una foto sin fecha de corte.** No hay histórico de
   existencias ni columna de fecha; sólo `modifieddate`. Tampoco cubre los 504 productos:
   únicamente 432 tienen fila de existencia.
4. **El tiempo de entrega no está en el proveedor.** `purchasing.vendor` no tiene columna de
   lead time; el valor declarado vive en `purchasing.productvendor.averageleadtime` (por par
   producto–proveedor, en días) y debe contrastarse con el histórico de órdenes
   (`shipdate - orderdate` por `vendorid`, promedio ≈ 9.05 días). No inventar un lead time
   único por proveedor.
5. **`purchasing.purchaseorderheader.status`** usa códigos: `1` pendiente (225 órdenes),
   `2` aprobada (12), `3` rechazada (86), `4` completa (3 689). No hay texto de estado.
6. **Órdenes de trabajo cerradas.** Las 72 591 órdenes de `production.workorder` tienen
   `enddate`; el conjunto es histórico y no representa trabajo en curso.
7. **Multidivisa.** 13 976 de 31 465 pedidos tienen `currencyrateid`; los importes están en la
   moneda del pedido. Para agregados se debe filtrar o convertir, no sumar monedas distintas.
8. **Estados degenerados.** Los 31 465 pedidos de venta están en `status = 5` (enviado) y todas
   las órdenes de trabajo tienen `enddate`: el conjunto es un histórico cerrado, útil para
   demanda y lead time, no para operación en vivo.
9. **Los datos de contacto y personales son sintéticos**, pero están sujetos a las mismas
   reglas de minimización en la API: no se exponen correos ni teléfonos en listados.

### 4.1 Dominios del port

El port define dominios en `public` que imitan los tipos del SQL Server original. Son alias, no
tablas: Django debe mapearlos al tipo base indicado.

| Dominio | Tipo base | Columnas | Uso |
|---|---|---|---|
| `"Name"` | `character varying(50)` | 90 | Nombres de producto, categoría, persona, proveedor |
| `"AccountNumber"` | `character varying(15)` | 2 | Número de cuenta de proveedor o cliente |
| `"OrderNumber"` | `character varying(25)` | 1 | `salesorderheader.salesordernumber` |
| `"Phone"` | `character varying(25)` | 7 | Teléfonos |
| `"Flag"` | `boolean` | 11 | Indicadores (`activeflag`, `finishedgoodsflag`, …) |
| `"NameStyle"` | `boolean` | 1 | `person.namestyle` |

En PostgreSQL estos nombres están entre comillas dobles porque conservan mayúsculas: se usan
como `public."Name"` y nunca como `Name` sin comillas.

## 5. Inventario de tablas

La columna **Alcance** indica si la tabla se usa en las historias actuales (catálogo,
inventario, ventas, compras, proveedores) o si queda fuera del alcance inicial.

| Tabla | Filas | Alcance |
|---|---|---|
| `humanresources.department` | 16 | Fuera del alcance inicial |
| `humanresources.employee` | 290 | Fuera del alcance inicial |
| `humanresources.employeedepartmenthistory` | 296 | Fuera del alcance inicial |
| `humanresources.employeepayhistory` | 316 | Fuera del alcance inicial |
| `humanresources.jobcandidate` | 13 | Fuera del alcance inicial |
| `humanresources.shift` | 3 | Fuera del alcance inicial |
| `person.address` | 19614 | Sí |
| `person.addresstype` | 6 | Fuera del alcance inicial |
| `person.businessentity` | 20777 | Sí |
| `person.businessentityaddress` | 19614 | Sí |
| `person.businessentitycontact` | 909 | Fuera del alcance inicial |
| `person.contacttype` | 20 | Fuera del alcance inicial |
| `person.countryregion` | 238 | Sí |
| `person.emailaddress` | 19972 | Fuera del alcance inicial |
| `person.password` | 19972 | Fuera del alcance inicial |
| `person.person` | 19972 | Sí |
| `person.personphone` | 19972 | Fuera del alcance inicial |
| `person.phonenumbertype` | 3 | Fuera del alcance inicial |
| `person.stateprovince` | 181 | Sí |
| `production.billofmaterials` | 2679 | Sí |
| `production.culture` | 8 | Fuera del alcance inicial |
| `production.document` | 13 | Fuera del alcance inicial |
| `production.illustration` | 5 | Fuera del alcance inicial |
| `production.location` | 14 | Sí |
| `production.product` | 504 | Sí |
| `production.productcategory` | 4 | Sí |
| `production.productcosthistory` | 395 | Sí |
| `production.productdescription` | 762 | Sí |
| `production.productdocument` | 32 | Fuera del alcance inicial |
| `production.productinventory` | 1069 | Sí |
| `production.productlistpricehistory` | 395 | Sí |
| `production.productmodel` | 128 | Sí |
| `production.productmodelillustration` | 7 | Fuera del alcance inicial |
| `production.productmodelproductdescriptionculture` | 762 | Sí |
| `production.productphoto` | 101 | Fuera del alcance inicial |
| `production.productproductphoto` | 504 | Fuera del alcance inicial |
| `production.productreview` | 4 | Fuera del alcance inicial |
| `production.productsubcategory` | 37 | Sí |
| `production.scrapreason` | 16 | Sí |
| `production.transactionhistory` | 113443 | Sí |
| `production.transactionhistoryarchive` | 89253 | Fuera del alcance inicial |
| `production.unitmeasure` | 38 | Sí |
| `production.workorder` | 72591 | Sí |
| `production.workorderrouting` | 67131 | Sí |
| `purchasing.productvendor` | 460 | Sí |
| `purchasing.purchaseorderdetail` | 8845 | Sí |
| `purchasing.purchaseorderheader` | 4012 | Sí |
| `purchasing.shipmethod` | 5 | Sí |
| `purchasing.vendor` | 104 | Sí |
| `sales.countryregioncurrency` | 109 | Fuera del alcance inicial |
| `sales.creditcard` | 19118 | Fuera del alcance inicial |
| `sales.currency` | 105 | Fuera del alcance inicial |
| `sales.currencyrate` | 13532 | Fuera del alcance inicial |
| `sales.customer` | 19820 | Sí |
| `sales.personcreditcard` | 19118 | Fuera del alcance inicial |
| `sales.salesorderdetail` | 121317 | Sí |
| `sales.salesorderheader` | 31465 | Sí |
| `sales.salesorderheadersalesreason` | 27647 | Sí |
| `sales.salesperson` | 17 | Sí |
| `sales.salespersonquotahistory` | 163 | Fuera del alcance inicial |
| `sales.salesreason` | 10 | Sí |
| `sales.salestaxrate` | 29 | Fuera del alcance inicial |
| `sales.salesterritory` | 10 | Sí |
| `sales.salesterritoryhistory` | 17 | Fuera del alcance inicial |
| `sales.shoppingcartitem` | 3 | Fuera del alcance inicial |
| `sales.specialoffer` | 16 | Sí |
| `sales.specialofferproduct` | 538 | Fuera del alcance inicial |
| `sales.store` | 701 | Sí |

## 6. Detalle de las tablas en alcance

Los nombres de columna son los reales en PostgreSQL. `Nulo` indica si la columna admite
`NULL`. La columna `Clave` marca `PK`, `UQ` o la referencia de cada clave foránea.


### `person.address`

Direcciones postales de personas y tiendas. Se usa para contexto de ubicación de proveedores; no para existencias.

Filas: **19614**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `addressid` | integer | no | PK |
| `addressline1` | character varying(60) | no |  |
| `addressline2` | character varying(60) | sí |  |
| `city` | character varying(30) | no |  |
| `stateprovinceid` | integer | no | FK -> person.stateprovince.stateprovinceid |
| `postalcode` | character varying(15) | no |  |
| `spatiallocation` | character varying(44) | sí |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `person.businessentity`

Raíz de identidad de personas y tiendas (`businessentityid`). Base de las relaciones polimórficas del origen.

Filas: **20777**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `businessentityid` | integer | no | PK |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `person.businessentityaddress`

Relación N:M entre identidad y dirección, con `addresstypeid` (facturación, envío, principal).

Filas: **19614**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `businessentityid` | integer | no | PK |
| `addressid` | integer | no | PK |
| `addresstypeid` | integer | no | PK |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `person.countryregion`

Países y regiones con código ISO de dos letras.

Filas: **238**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `countryregioncode` | character varying(3) | no | PK |
| `name` | "Name" | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `person.person`

Personas: nombre, apellido y tipo (`persontype`: `EM` empleado, `GC` contacto general, `IN` cliente individual, `SC` contacto de tienda, `SP` vendedor, `VC` proveedor). No expone datos de contacto en listados.

Filas: **19972**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `businessentityid` | integer | no | PK |
| `persontype` | character(2) | no |  |
| `namestyle` | "NameStyle" | no |  |
| `title` | character varying(8) | sí |  |
| `firstname` | "Name" | no |  |
| `middlename` | "Name" | sí |  |
| `lastname` | "Name" | no |  |
| `suffix` | character varying(10) | sí |  |
| `emailpromotion` | integer | no |  |
| `additionalcontactinfo` | xml | sí |  |
| `demographics` | xml | sí |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `person.stateprovince`

Provincias/estados con `countryregioncode`, `territoryid` y código ISO.

Filas: **181**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `stateprovinceid` | integer | no | PK |
| `stateprovincecode` | character(3) | no |  |
| `countryregioncode` | character varying(3) | no | FK -> person.countryregion.countryregioncode |
| `isonlystateprovinceflag` | "Flag" | no |  |
| `name` | "Name" | no |  |
| `territoryid` | integer | no | FK -> sales.salesterritory.territoryid |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.billofmaterials`

Estructura de materiales por producto y periodo de vigencia (`startdate`/`enddate`). Útil para explosión de componentes; no para existencias.

Filas: **2679**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `billofmaterialsid` | integer | no | PK |
| `productassemblyid` | integer | sí | FK -> production.product.productid |
| `componentid` | integer | no | FK -> production.product.productid |
| `startdate` | timestamp without time zone | no |  |
| `enddate` | timestamp without time zone | sí |  |
| `unitmeasurecode` | character(3) | no | FK -> production.unitmeasure.unitmeasurecode |
| `bomlevel` | smallint | no |  |
| `perassemblyqty` | numeric(8,2) | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.location`

Las 14 ubicaciones de inventario (`locationid`, `name`, `costrate`, `availability`). Es la dimensión de ubicación de `productinventory`.

Filas: **14**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `locationid` | integer | no | PK |
| `name` | "Name" | no |  |
| `costrate` | numeric | no |  |
| `availability` | numeric(8,2) | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.product`

Catálogo maestro de 504 productos: nombre, número, color, tamaño, `listprice`, `standardcost`, subcategoría, modelo y fechas de vigencia (`sellstartdate`, `sellenddate`, `discontinueddate`).

Filas: **504**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `productid` | integer | no | PK |
| `name` | "Name" | no |  |
| `productnumber` | character varying(25) | no |  |
| `makeflag` | "Flag" | no |  |
| `finishedgoodsflag` | "Flag" | no |  |
| `color` | character varying(15) | sí |  |
| `safetystocklevel` | smallint | no |  |
| `reorderpoint` | smallint | no |  |
| `standardcost` | numeric | no |  |
| `listprice` | numeric | no |  |
| `size` | character varying(5) | sí |  |
| `sizeunitmeasurecode` | character(3) | sí | FK -> production.unitmeasure.unitmeasurecode |
| `weightunitmeasurecode` | character(3) | sí | FK -> production.unitmeasure.unitmeasurecode |
| `weight` | numeric(8,2) | sí |  |
| `daystomanufacture` | integer | no |  |
| `productline` | character(2) | sí |  |
| `class` | character(2) | sí |  |
| `style` | character(2) | sí |  |
| `productsubcategoryid` | integer | sí | FK -> production.productsubcategory.productsubcategoryid |
| `productmodelid` | integer | sí | FK -> production.productmodel.productmodelid |
| `sellstartdate` | timestamp without time zone | no |  |
| `sellenddate` | timestamp without time zone | sí |  |
| `discontinueddate` | timestamp without time zone | sí |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.productcategory`

Las 4 categorías comerciales (Bikes, Components, Clothing, Accessories). Sin jerarquía propia: la subcategoría apunta aquí.

Filas: **4**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `productcategoryid` | integer | no | PK |
| `name` | "Name" | no |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.productcosthistory`

Costo estándar por producto con periodo de vigencia. Fuente para cálculos de costo; no confundir con `product.standardcost`.

Filas: **395**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `productid` | integer | no | PK |
| `startdate` | timestamp without time zone | no | PK |
| `enddate` | timestamp without time zone | sí |  |
| `standardcost` | numeric | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.productdescription`

Descripciones localizadas de producto/modelo. Texto libre; no usar para clasificar.

Filas: **762**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `productdescriptionid` | integer | no | PK |
| `description` | character varying(400) | no |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.productinventory`

Existencias por producto y ubicación (`quantity` en `smallint`). Foto sin fecha: sólo 432 de 504 productos tienen fila y no hay histórico.

Filas: **1069**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `productid` | integer | no | PK |
| `locationid` | integer | no | PK |
| `shelf` | character varying(10) | no |  |
| `bin` | smallint | no |  |
| `quantity` | smallint | no |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.productlistpricehistory`

Precio de lista por producto con periodo de vigencia.

Filas: **395**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `productid` | integer | no | PK |
| `startdate` | timestamp without time zone | no | PK |
| `enddate` | timestamp without time zone | sí |  |
| `listprice` | numeric | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.productmodel`

Modelos de producto (agrupan variantes por talla/color).

Filas: **128**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `productmodelid` | integer | no | PK |
| `name` | "Name" | no |  |
| `catalogdescription` | xml | sí |  |
| `instructions` | xml | sí |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.productmodelproductdescriptionculture`

Traducciones de descripción por modelo e idioma (`cultureid`: `en`, `es`, …).

Filas: **762**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `productmodelid` | integer | no | PK |
| `productdescriptionid` | integer | no | PK |
| `cultureid` | character(6) | no | PK |
| `modifieddate` | timestamp without time zone | no |  |


### `production.productsubcategory`

Subcategorías (37) con su categoría padre. Nivel más fino de clasificación comercial.

Filas: **37**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `productsubcategoryid` | integer | no | PK |
| `productcategoryid` | integer | no | FK -> production.productcategory.productcategoryid |
| `name` | "Name" | no |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.scrapreason`

Catálogo de motivos de desecho usados por `production.workorder`.

Filas: **16**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `scrapreasonid` | integer | no | PK |
| `name` | "Name" | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.transactionhistory`

Libro de transacciones que afectan inventario: `S` (salida por venta), `P` (entrada por compra), `W` (entrada por orden de trabajo). `quantity` siempre positiva; `actualcost` en la moneda del origen. Rango 2013-07-31 → 2014-08-03.

Filas: **113443**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `transactionid` | integer | no | PK |
| `productid` | integer | no | FK -> production.product.productid |
| `referenceorderid` | integer | no |  |
| `referenceorderlineid` | integer | no |  |
| `transactiondate` | timestamp without time zone | no |  |
| `transactiontype` | character(1) | no |  |
| `quantity` | integer | no |  |
| `actualcost` | numeric | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.unitmeasure`

Unidades de medida (`unitmeasurecode`, `name`). Se usa para etiquetar cantidades en la API.

Filas: **38**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `unitmeasurecode` | character(3) | no | PK |
| `name` | "Name" | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `production.workorder`

Órdenes de trabajo de fabricación: producto, `orderqty`, `stockedqty`, `scrappedqty`, `startdate`, `enddate`, `duedate`, motivo de desecho. Histórico: todas están cerradas.

Filas: **72591**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `workorderid` | integer | no | PK |
| `productid` | integer | no | FK -> production.product.productid |
| `orderqty` | integer | no |  |
| `scrappedqty` | smallint | no |  |
| `startdate` | timestamp without time zone | no |  |
| `enddate` | timestamp without time zone | sí |  |
| `duedate` | timestamp without time zone | no |  |
| `scrapreasonid` | integer | sí | FK -> production.scrapreason.scrapreasonid |
| `modifieddate` | timestamp without time zone | no |  |


### `production.workorderrouting`

Operaciones y tiempos por orden de trabajo y estación. No se usa en las consultas de inventario.

Filas: **67131**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `workorderid` | integer | no | PK |
| `productid` | integer | no | PK |
| `operationsequence` | smallint | no | PK |
| `locationid` | integer | no | FK -> production.location.locationid |
| `scheduledstartdate` | timestamp without time zone | no |  |
| `scheduledenddate` | timestamp without time zone | no |  |
| `actualstartdate` | timestamp without time zone | sí |  |
| `actualenddate` | timestamp without time zone | sí |  |
| `actualresourcehrs` | numeric(9,4) | sí |  |
| `plannedcost` | numeric | no |  |
| `actualcost` | numeric | sí |  |
| `modifieddate` | timestamp without time zone | no |  |


### `purchasing.productvendor`

Relación producto–proveedor: `averageleadtime` (días declarados), `lastreceiptcost`, `lastreceiptdate`, `standardprice`, `minorderqty`, `maxorderqty`, `onorderqty`. Es la fuente declarada de lead time y debe contrastarse con el histórico.

Filas: **460**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `productid` | integer | no | PK |
| `businessentityid` | integer | no | PK |
| `averageleadtime` | integer | no |  |
| `standardprice` | numeric | no |  |
| `lastreceiptcost` | numeric | sí |  |
| `lastreceiptdate` | timestamp without time zone | sí |  |
| `minorderqty` | integer | no |  |
| `maxorderqty` | integer | no |  |
| `onorderqty` | integer | sí |  |
| `unitmeasurecode` | character(3) | no | FK -> production.unitmeasure.unitmeasurecode |
| `modifieddate` | timestamp without time zone | no |  |


### `purchasing.purchaseorderdetail`

Líneas de orden de compra: producto, `orderqty`, `unitprice`, `receivedqty`, `rejectedqty`, `stockedqty`.

Filas: **8845**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `purchaseorderid` | integer | no | PK |
| `purchaseorderdetailid` | integer | no | PK |
| `duedate` | timestamp without time zone | no |  |
| `orderqty` | smallint | no |  |
| `productid` | integer | no | FK -> production.product.productid |
| `unitprice` | numeric | no |  |
| `receivedqty` | numeric(8,2) | no |  |
| `rejectedqty` | numeric(8,2) | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `purchasing.purchaseorderheader`

Cabecera de orden de compra: proveedor, método de envío, `orderdate`, `shipdate` (nunca nula), `subtotal`, `taxamt`, `freight`, `totaldue`, `status` (1 pendiente, 2 aprobada, 3 rechazada, 4 completa).

Filas: **4012**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `purchaseorderid` | integer | no | PK |
| `revisionnumber` | smallint | no |  |
| `status` | smallint | no |  |
| `employeeid` | integer | no | FK -> humanresources.employee.businessentityid |
| `vendorid` | integer | no | FK -> purchasing.vendor.businessentityid |
| `shipmethodid` | integer | no | FK -> purchasing.shipmethod.shipmethodid |
| `orderdate` | timestamp without time zone | no |  |
| `shipdate` | timestamp without time zone | sí |  |
| `subtotal` | numeric | no |  |
| `taxamt` | numeric | no |  |
| `freight` | numeric | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `purchasing.shipmethod`

Métodos de envío con costo base y recargo por libra. Explica parte de la variación del lead time.

Filas: **5**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `shipmethodid` | integer | no | PK |
| `name` | "Name" | no |  |
| `shipbase` | numeric | no |  |
| `shiprate` | numeric | no |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `purchasing.vendor`

Proveedores: cuenta, nombre, nivel de crédito, indicador de preferente, `activeflag`. Sin columna de tiempo de entrega: el lead time está en `productvendor`.

Filas: **104**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `businessentityid` | integer | no | PK |
| `accountnumber` | "AccountNumber" | no |  |
| `name` | "Name" | no |  |
| `creditrating` | smallint | no |  |
| `preferredvendorstatus` | "Flag" | no |  |
| `activeflag` | "Flag" | no |  |
| `purchasingwebserviceurl` | character varying(1024) | sí |  |
| `modifieddate` | timestamp without time zone | no |  |


### `sales.customer`

Clientes: tienda (`storeid`) o persona (`personid`) con `territoryid`. 635 de 19 820 clientes tienen ambas referencias informadas; no asumir exclusividad.

Filas: **19820**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `customerid` | integer | no | PK |
| `personid` | integer | sí | FK -> person.person.businessentityid |
| `storeid` | integer | sí | FK -> sales.store.businessentityid |
| `territoryid` | integer | sí | FK -> sales.salesterritory.territoryid |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `sales.salesorderdetail`

Líneas de pedido: producto, `orderqty`, `unitprice`, `unitpricediscount`, `linetotal`. Fuente de la demanda histórica.

Filas: **121317**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `salesorderid` | integer | no | PK |
| `salesorderdetailid` | integer | no | PK |
| `carriertrackingnumber` | character varying(25) | sí |  |
| `orderqty` | smallint | no |  |
| `productid` | integer | no |  |
| `specialofferid` | integer | no |  |
| `unitprice` | numeric | no |  |
| `unitpricediscount` | numeric | no |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `sales.salesorderheader`

Cabecera de pedido: cliente, vendedor, territorio, fechas (`orderdate`, `duedate`, `shipdate`), importes, `onlineorderflag`, `status`. Todos los pedidos están en estado 5 (enviado).

Filas: **31465**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `salesorderid` | integer | no | PK |
| `revisionnumber` | smallint | no |  |
| `orderdate` | timestamp without time zone | no |  |
| `duedate` | timestamp without time zone | no |  |
| `shipdate` | timestamp without time zone | sí |  |
| `status` | smallint | no |  |
| `onlineorderflag` | "Flag" | no |  |
| `purchaseordernumber` | "OrderNumber" | sí |  |
| `accountnumber` | "AccountNumber" | sí |  |
| `customerid` | integer | no | FK -> sales.customer.customerid |
| `salespersonid` | integer | sí | FK -> sales.salesperson.businessentityid |
| `territoryid` | integer | sí | FK -> sales.salesterritory.territoryid |
| `billtoaddressid` | integer | no | FK -> person.address.addressid |
| `shiptoaddressid` | integer | no | FK -> person.address.addressid |
| `shipmethodid` | integer | no | FK -> purchasing.shipmethod.shipmethodid |
| `creditcardid` | integer | sí | FK -> sales.creditcard.creditcardid |
| `creditcardapprovalcode` | character varying(15) | sí |  |
| `currencyrateid` | integer | sí | FK -> sales.currencyrate.currencyrateid |
| `subtotal` | numeric | no |  |
| `taxamt` | numeric | no |  |
| `freight` | numeric | no |  |
| `totaldue` | numeric | sí |  |
| `comment` | character varying(128) | sí |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `sales.salesorderheadersalesreason`

Motivos de venta por pedido. Informativo; no interviene en cálculos de inventario.

Filas: **27647**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `salesorderid` | integer | no | PK |
| `salesreasonid` | integer | no | PK |
| `modifieddate` | timestamp without time zone | no |  |


### `sales.salesperson`

Vendedores con cuota, comisión, territorio y ventas acumuladas (`salesytd`, `saleslastyear`).

Filas: **17**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `businessentityid` | integer | no | PK |
| `territoryid` | integer | sí | FK -> sales.salesterritory.territoryid |
| `salesquota` | numeric | sí |  |
| `bonus` | numeric | no |  |
| `commissionpct` | numeric | no |  |
| `salesytd` | numeric | no |  |
| `saleslastyear` | numeric | no |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `sales.salesreason`

Catálogo de motivos de venta (promoción, precio, etc.).

Filas: **10**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `salesreasonid` | integer | no | PK |
| `name` | "Name" | no |  |
| `reasontype` | "Name" | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `sales.salesterritory`

Territorios de venta con país, grupo regional y cuotas. Dimensión geográfica de ventas.

Filas: **10**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `territoryid` | integer | no | PK |
| `name` | "Name" | no |  |
| `countryregioncode` | character varying(3) | no | FK -> person.countryregion.countryregioncode |
| `group` | character varying(50) | no |  |
| `salesytd` | numeric | no |  |
| `saleslastyear` | numeric | no |  |
| `costytd` | numeric | no |  |
| `costlastyear` | numeric | no |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `sales.specialoffer`

Ofertas y descuentos con vigencia y porcentaje. Explica `unitpricediscount` en las líneas.

Filas: **16**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `specialofferid` | integer | no | PK |
| `description` | character varying(255) | no |  |
| `discountpct` | numeric | no |  |
| `type` | character varying(50) | no |  |
| `category` | character varying(50) | no |  |
| `startdate` | timestamp without time zone | no |  |
| `enddate` | timestamp without time zone | no |  |
| `minqty` | integer | no |  |
| `maxqty` | integer | sí |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |


### `sales.store`

Tiendas minoristas: nombre, número de cuenta, demografía (ingresos, tamaño, número de empleados).

Filas: **701**.

| Columna | Tipo | Nulo | Clave |
|---|---|---|---|
| `businessentityid` | integer | no | PK |
| `name` | "Name" | no |  |
| `salespersonid` | integer | sí | FK -> sales.salesperson.businessentityid |
| `demographics` | xml | sí |  |
| `rowguid` | uuid | no |  |
| `modifieddate` | timestamp without time zone | no |  |

