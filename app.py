
import streamlit as st
import pandas as pd
import unicodedata
from datetime import datetime
import re
from io import BytesIO

st.set_page_config(page_title="Agravos - Verificação de Notificação", layout="wide")

# Função para normalizar texto
def normalize_text(text):
    if pd.isna(text):
        return ""
    text = str(text).strip().upper()
    text = ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn')
    return text

# Função para validar senha
def validar_senha(senha):
    return bool(re.match(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*(),.?":{}|<>]).{6,}$', senha))

# Termo LGPD
st.title("📑 Agravos - Verificação de Notificação")
st.markdown("**ATENÇÃO:** Este aplicativo trata dados sensíveis. O uso deve seguir a Lei Geral de Proteção de Dados (LGPD).")
concordo = st.checkbox("Li e concordo com o termo de confidencialidade e LGPD para prosseguir.")

if not concordo:
    st.stop()

# Upload dos documentos
st.header("📂 Upload de Arquivos")
doc01 = st.file_uploader("Documento 01 - Lista de indivíduos (.xls/.xlsx)", type=["xls","xlsx"])
doc02 = st.file_uploader("Documento 02 - Base de notificações (.xls/.xlsx)", type=["xls","xlsx"])
doc03 = st.file_uploader("Documento 03 - Lista de CIDs obrigatórios (.xls/.xlsx/.csv)", type=["xls","xlsx","csv"])

# Upload das logomarcas
st.sidebar.header("⚙️ Configurações do Relatório")
logo_inst = st.sidebar.file_uploader("Logomarca da Instituição", type=["png","jpg"])
logo_prog = st.sidebar.file_uploader("Logomarca do Programa", type=["png","jpg"])

# Senha obrigatória para gerar relatório
senha_relatorio = st.sidebar.text_input("Defina uma senha para proteger o relatório:", type="password")

# Botão de processamento
if st.button("▶️ Gerar Relatório"):
    if not (doc01 and doc02 and doc03):
        st.error("Você deve enviar todos os documentos (01, 02 e 03).")
        st.stop()

    if not validar_senha(senha_relatorio):
        st.error("Senha inválida! Use letras maiúsculas, minúsculas, números e caracteres especiais (mín. 6 caracteres).")
        st.stop()

    # Leitura dos documentos
    df1 = pd.read_excel(doc01)
    df2 = pd.read_excel(doc02)
    if doc03.name.endswith(".csv"):
        cid_list = pd.read_csv(doc03).iloc[:,0].astype(str).str.strip().tolist()
    else:
        cid_list = pd.read_excel(doc03).iloc[:,0].astype(str).str.strip().tolist()

    # Normalização
    df1["__NOME__"] = df1["Nome"].apply(normalize_text)
    df2["__NOME__"] = df2["Nome"].apply(normalize_text)
    df1["__CID__"] = df1["CID-10"].astype(str).str.strip()

    # Processamento
    resultados = []
    for _, row in df1.iterrows():
        if row["__CID__"] not in cid_list:
            continue
        encontrado = df2[df2["__NOME__"] == row["__NOME__"]]
        if encontrado.empty:
            resultados.append({
                "Nome": row["Nome"],
                "Data de Nascimento": row.get("Data de Nascimento", ""),
                "Nome da Mãe": row.get("Nome da Mãe", ""),
                "CID-10": row["CID-10"],
                "Situação": "Não notificado"
            })

    if not resultados:
        st.success("Nenhum indivíduo não notificado encontrado!")
    else:
        df_result = pd.DataFrame(resultados)
        st.dataframe(df_result)

        # Exportar Excel
        output_xls = BytesIO()
        with pd.ExcelWriter(output_xls, engine="xlsxwriter") as writer:
            df_result.to_excel(writer, index=False, sheet_name="Não Notificados")
        st.download_button("📥 Baixar Excel", data=output_xls.getvalue(), file_name="relatorio_nao_notificados.xlsx")

        # Exportar PDF simples (texto)
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.pdfgen import canvas
        from reportlab.lib.units import mm

        pdf_buffer = BytesIO()
        c = canvas.Canvas(pdf_buffer, pagesize=landscape(A4))
        width, height = landscape(A4)

        titulo = f"Relatório Final de Agravos Não Notificados no Sinan_Net em {datetime.now().strftime('%d/%m/%Y')}"
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(width/2, height-20*mm, titulo)

        c.setFont("Helvetica", 8)
        textobject = c.beginText(10*mm, height-30*mm)
        for i, row in df_result.iterrows():
            textobject.textLine(f"{row['Nome']} | {row['Data de Nascimento']} | {row['Nome da Mãe']} | {row['CID-10']} | {row['Situação']}")
        c.drawText(textobject)

        c.setFont("Helvetica-Oblique", 8)
        c.drawCentredString(width/2, 10*mm, f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        c.save()

        st.download_button("📥 Baixar PDF", data=pdf_buffer.getvalue(), file_name="relatorio_nao_notificados.pdf")
