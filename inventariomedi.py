import json
import os
import urllib.parse
from datetime import datetime
import pandas as pd
import requests
import streamlit as st

# Configuración de la ventana y vista móvil
st.set_page_config(
    page_title="Super Tienda Ashly", page_icon="🛒", layout="centered"
)

ARCHIVO_PRODUCTOS = "productos.json"
ARCHIVO_VENTAS = "ventas.json"

# ==================== CONFIGURACIÓN DE WHATSAPP ====================
PHONE_NUMBER = "+50312345678"  # Cambia por tu número con código de país
API_KEY = "TU_API_KEY_CALLMEBOT"  # Tu API Key enviada por el bot de WhatsApp


def enviar_alerta_whatsapp(producto_nombre, stock_actual, stock_minimo):
  if PHONE_NUMBER != "+50312345678" and API_KEY != "TU_API_KEY_CALLMEBOT":
    mensaje = (
        f"⚠️ *ALERTA DE STOCK - SUPER TIENDA ASHLY*\n\n"
        f"El producto *{producto_nombre}* ha alcanzado su límite crítico.\n"
        f"📉 Stock Actual: {stock_actual}\n"
        f"🛑 Stock Mínimo Configurado: {stock_minimo}"
    )
    url = f"https://api.callmebot.com/whatsapp.php?phone={PHONE_NUMBER}&text={urllib.parse.quote(mensaje)}&apikey={API_KEY}"
    try:
      requests.get(url, timeout=5)
    except Exception as e:
      print(f"Error enviando notificación por WhatsApp: {e}")


# ==================== CARGA Y GUARDADO DE DATOS ====================
def cargar_datos(archivo, por_defecto):
  if os.path.exists(archivo):
    try:
      with open(archivo, "r", encoding="utf-8") as f:
        return json.load(f)
    except Exception:
      return por_defecto
  return por_defecto


def guardar_datos(archivo, datos):
  with open(archivo, "w", encoding="utf-8") as f:
    json.dump(datos, f, ensure_ascii=False, indent=4)


# Cargar base de datos local
productos = cargar_datos(ARCHIVO_PRODUCTOS, [])
ventas = cargar_datos(ARCHIVO_VENTAS, [])

st.title("🛒 Super Tienda Ashly")

# Menú lateral para celulares
opcion = st.sidebar.radio(
    "Menú Principal",
    [
        "Punto de Venta 🛒",
        "Nuevo Producto ✨",
        "Inventario 📊",
        "Historial de Tickets 📄",
        "Estadísticas y Más Vendidos 📈",
    ],
)

# ----------------- 1. NUEVO PRODUCTO -----------------
if opcion == "Nuevo Producto ✨":
  st.subheader("📝 Registrar Nuevo Producto")

  codigo = st.text_input("Código de Producto / Código de Barras")
  nombre = st.text_input("Nombre del Producto")
  descripcion = st.text_input("Descripción")
  caducidad = st.date_input("Fecha de Caducidad")
  precio = st.number_input("Precio de Venta ($)", min_value=0.0, step=0.10)

  st.divider()
  st.markdown("#### 📦 Control de Inventario y Alertas")
  stock = st.number_input(
      "Stock Inicial (Cantidad a ingresar)", min_value=1, step=1
  )
  stock_minimo = st.number_input(
      "Límite Mínimo de Alerta (WhatsApp)",
      min_value=1,
      value=3,
      step=1,
      help="Se enviará una alerta a tu WhatsApp cuando el stock caiga a esta cantidad o menos.",
  )

  if st.button("Guardar Producto", type="primary", use_container_width=True):
    if codigo and nombre and precio > 0:
      if any(p.get("codigo") == codigo for p in productos):
        st.error("Error: Este código de producto ya existe.")
      else:
        nuevo = {
            "codigo": codigo,
            "nombre": nombre,
            "descripcion": descripcion,
            "caducidad": str(caducidad),
            "precio": precio,
            "stock": int(stock),
            "stock_minimo": int(stock_minimo),
        }
        productos.append(nuevo)
        guardar_datos(ARCHIVO_PRODUCTOS, productos)
        st.success("¡Producto guardado exitosamente!")
    else:
      st.warning("Completa los campos obligatorios: Código, Nombre y Precio.")

# ----------------- 2. PUNTO DE VENTA -----------------
elif opcion == "Punto de Venta 🛒":
  st.subheader("🛍️ Realizar Venta")

  if not productos:
    st.warning("No hay productos registrados en el sistema.")
  else:
    opciones_prod = [
        f"{p.get('codigo', 'N/A')} - {p.get('nombre', 'Sin nombre')}"
        for p in productos
    ]
    prod_text = st.selectbox("Seleccionar o buscar producto:", opciones_prod)
    codigo_actual = prod_text.split(" - ")[0]
    producto_sel = next(
        (p for p in productos if p.get("codigo") == codigo_actual), None
    )

    if producto_sel:
      stock_disponible = producto_sel.get("stock", 0)
      precio_unitario = producto_sel.get("precio", 0.0)

      st.info(
          f"**Precio:** ${precio_unitario:.2f} | **Stock"
          f" Disponible:** {stock_disponible} unidades"
      )

      cant = st.number_input(
          "Cantidad a vender",
          min_value=1,
          max_value=max(1, stock_disponible),
          step=1,
      )
      total = cant * precio_unitario
      st.markdown(f"### **Total: ${total:.2f}**")

      pago = st.number_input("Efectivo recibido ($)", min_value=0.0, step=0.50)

      if st.button(
          "Confirmar Venta y Generar Ticket",
          type="primary",
          use_container_width=True,
      ):
        if pago < total:
          st.error(f"Efectivo insuficiente. Faltan ${(total - pago):.2f}")
        elif stock_disponible < cant:
          st.error("No hay suficiente stock disponible.")
        else:
          # Descontar stock del producto
          producto_sel["stock"] = stock_disponible - cant
          guardar_datos(ARCHIVO_PRODUCTOS, productos)

          # Enviar alerta por WhatsApp si alcanzó el stock mínimo
          stock_minimo_val = producto_sel.get("stock_minimo", 0)
          if producto_sel["stock"] <= stock_minimo_val:
            enviar_alerta_whatsapp(
                producto_sel.get("nombre", "Producto"),
                producto_sel["stock"],
                stock_minimo_val,
            )
            st.warning(
                f"⚠️ Alerta: El producto '{producto_sel.get('nombre')}' ha alcanzado su stock mínimo ({producto_sel['stock']} restantes). Notificación enviada."
            )

          # Registrar Venta
          cambio = pago - total
          num_fac = f"FAC-{len(ventas) + 1:05d}"
          fecha_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

          datos_v = {
              "factura": num_fac,
              "fecha": fecha_str,
              "codigo": producto_sel.get("codigo", ""),
              "nombre": producto_sel.get("nombre", "Producto"),
              "cantidad": cant,
              "precio": precio_unitario,
              "total": total,
              "pago": pago,
              "cambio": cambio,
          }
          ventas.append(datos_v)
          guardar_datos(ARCHIVO_VENTAS, ventas)

          st.success("¡Venta realizada con éxito!")
          st.code(
              f"""
=========================================
          SUPER TIENDA ASHLY          
       ¡Gracias por su compra!         
=========================================
 N° Factura : {num_fac}
 Fecha      : {fecha_str}
-----------------------------------------
 CANT  DESCRIPCIÓN        P.UNIT   TOTAL 
-----------------------------------------
 {cant:<5} {producto_sel.get('nombre', '')[:15]:<16} ${precio_unitario:<7.2f} ${total:.2f}
-----------------------------------------
 TOTAL A PAGAR:                ${total:.2f}
 EFECTIVO ENTREGADO:           ${pago:.2f}
 CAMBIO / VUELTO:              ${cambio:.2f}
=========================================
          """,
              language="text",
          )

# ----------------- 3. INVENTARIO -----------------
elif opcion == "Inventario 📊":
  st.subheader("📦 Estado del Inventario")
  if productos:
    df_prod = pd.DataFrame(productos)
    cols = ["codigo", "nombre", "precio", "stock", "stock_minimo", "caducidad"]
    # Asegurar que existan todas las columnas antes de mostrar la tabla
    for c in cols:
      if c not in df_prod.columns:
        df_prod[c] = None

    st.dataframe(df_prod[cols], use_container_width=True)
  else:
    st.info("No hay productos registrados en la base de datos.")

# ----------------- 4. HISTORIAL DE TICKETS (ELIMINAR TICKET) -----------------
elif opcion == "Historial de Tickets 📄":
  st.subheader("📄 Historial de Ventas")

  if not ventas:
    st.info("No hay registros de ventas.")
  else:
    for idx, v in enumerate(reversed(ventas)):
      idx_real = len(ventas) - 1 - idx
      num_fac = v.get("factura", f"FAC-{idx_real+1}")
      nombre_prod = v.get("nombre", "Producto")
      total_v = v.get("total", 0.0)

      with st.expander(f"Ticket {num_fac} - {nombre_prod} (${total_v:.2f})"):
        st.write(f"**Fecha:** {v.get('fecha', 'N/A')}")
        st.write(f"**Producto:** {nombre_prod}")
        st.write(f"**Cantidad:** {v.get('cantidad', 0)}")
        st.write(f"**Total:** ${total_v:.2f}")

        if st.button(f"🗑️ Eliminar Ticket {num_fac}", key=f"del_{idx_real}"):
          ventas.pop(idx_real)
          guardar_datos(ARCHIVO_VENTAS, ventas)
          st.success("Ticket eliminado.")
          st.rerun()

# ----------------- 5. ESTADÍSTICAS Y MÁS VENDIDOS -----------------
elif opcion == "Estadísticas y Más Vendidos 📈":
  st.subheader("📈 Reportes de Ventas")

  if not ventas:
    st.info("Aún no hay datos de ventas registrados.")
  else:
    df_ventas = pd.DataFrame(ventas)

    if "fecha" in df_ventas.columns:
      df_ventas["fecha_dt"] = pd.to_datetime(
          df_ventas["fecha"], errors="coerce"
      )

      mes_actual = datetime.now().month
      anio_actual = datetime.now().year

      ventas_mes = df_ventas[
          (df_ventas["fecha_dt"].dt.month == mes_actual)
          & (df_ventas["fecha_dt"].dt.year == anio_actual)
      ]

      total_unidades_mes = (
          ventas_mes["cantidad"].sum()
          if not ventas_mes.empty and "cantidad" in ventas_mes
          else 0
      )
      ingresos_mes = (
          ventas_mes["total"].sum()
          if not ventas_mes.empty and "total" in ventas_mes
          else 0.0
      )

      st.markdown("### 🗓️ Resumen del Mes Actual")
      col1, col2 = st.columns(2)
      col1.metric("Unidades Vendidas", f"{int(total_unidades_mes)} pcs")
      col2.metric("Ingresos Totales", f"${ingresos_mes:.2f}")

    st.divider()
    st.markdown("### 🔥 Productos Más Vendidos")

    if "nombre" in df_ventas.columns and "cantidad" in df_ventas.columns:
      mas_vendidos = (
          df_ventas.groupby("nombre")["cantidad"]
          .sum()
          .reset_index()
          .sort_values(by="cantidad", ascending=False)
      )

      st.dataframe(
          mas_vendidos.rename(
              columns={"nombre": "Producto", "cantidad": "Total Vendido"}
          ),
          use_container_width=True,
      )