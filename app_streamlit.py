import streamlit as st

from core.calculadora import calcular_pcr, obtener_resumen_bolsa


# ============================================================================
# Configuración de página
# ============================================================================

st.set_page_config(
    page_title="Calculadora PCR",
    page_icon="♻️",
    layout="centered"
)


# ============================================================================
# Título
# ============================================================================

st.title("♻️ Calculadora de Contenido PCR")

st.markdown(
    """
    Calcula el contenido PCR real de una bolsa flexible
    considerando dimensiones, calibre y aditamentos.
    """
)


# ============================================================================
# Entradas
# ============================================================================

st.subheader("Dimensiones de la bolsa")

col1, col2 = st.columns(2)

with col1:
    longitud_bolsa = st.number_input(
        "Longitud bolsa (mm)",
        min_value=0.0,
        value=None,
        step=1.0
    )

    ancho_bolsa = st.number_input(
        "Ancho bolsa (mm)",
        min_value=0.0,
        value=None,
        step=1.0
    )

with col2:
    longitud_fuelle = st.number_input(
        "Fuelle (mm)",
        min_value=0.0,
        value=None,
        step=1.0
    )

    calibre = st.number_input(
        "Calibre total (µm)",
        min_value=100.0,
        value=None,
        step=5.0
    )


# ============================================================================
# Aditamentos
# ============================================================================

st.subheader("Aditamento")

aditamento_seleccionado = st.selectbox(
    "Seleccione el tipo de aditamento",
    [
        "Sin aditamento",
        "Válvula 15 mm",
        "Válvula 28 mm"
    ]
)

ADITAMENTOS = {
    "Sin aditamento": 0.0,
    "Válvula 15 mm": 3.0,
    "Válvula 28 mm": 6.1
}

peso_aditamento = ADITAMENTOS[aditamento_seleccionado]


# ============================================================================
# Cálculo
# ============================================================================

if st.button("Calcular PCR", type="primary"):

    resultado = obtener_resumen_bolsa(
        longitud_bolsa=longitud_bolsa,
        longitud_fuelle=longitud_fuelle,
        ancho_bolsa=ancho_bolsa,
        calibre=calibre,
        aditamento=peso_aditamento
    )

    st.success("Cálculo completado")

    st.metric(
    label="Contenido PCR",
    value=f"{resultado['porcentaje_pcr']:.0f} %"
)

    st.divider()

    st.subheader("Detalle del cálculo")

    tabla_resultados = {
        "Concepto": [
            "Peso bolsa",
            "Peso flexible",
            "Peso PET",
            "Peso aditamento",
            "Peso PCR"
        ],
        "Valor [g]": [
            f"{resultado['peso_bolsa']:.4f}",
            f"{resultado['peso_flexible']:.4f}",
            f"{resultado['peso_pet']:.3e}",
            f"{resultado['peso_aditamento']:.4f}",
            f"{resultado['peso_pcr']:.4f}"
        ]
    }

    st.table(tabla_resultados)
