import streamlit as st
import re
import pandas as pd

# Configuração da página do site
st.set_page_config(page_title="Mini Teamcenter PDM", layout="wide", page_icon="⚙️")

# Inicializando o nosso "Banco de Dados" na memória para o teste
if 'pdm_db' not in st.session_state:
    st.session_state.pdm_db = [
        # Massa de dados inicial para teste
        {"part_number": "A1B2", "tipo": "F (Roda)", "polegada": "15", "versao": "aa", "sufixo": "Principal", "arquivo": "F15-A1B2_aa.pdf", "status": "Ativo"},
        {"part_number": "A1B2", "tipo": "F (Roda)", "polegada": "15", "versao": "aa", "sufixo": "-mod", "arquivo": "F15-A1B2_aa-mod.pdf", "status": "Ativo"},
        {"part_number": "A1B2", "tipo": "F (Roda)", "polegada": "15", "versao": "aa", "sufixo": "-usi", "arquivo": "F15-A1B2_aa-usi.pdf", "status": "Ativo"},
    ]

st.title("⚙️ Sistema PDM - Desenhos Técnicos")
st.caption("Protótipo funcional para validação de regras de negócio e controle de revisões")

# --- ÁREA DE UPLOAD E LEITURA DE REGRAS ---
st.header("📤 Upload de Novo Desenho/Variável")
uploaded_file = st.file_uploader("Arraste ou selecione o desenho (Padrão esperado: TIPOPOLEGADA-PARTNUMBER_VERSAO[-VARIAVEL].pdf)", type=["pdf", "dwg"])

if uploaded_file is not None:
    filename = uploaded_file.name
    st.info(f"Analisando arquivo: `{filename}`")
    
    # Expressão regular para destrinchar o nome do arquivo com base nas suas regras
    # Exemplo: F15-A1B2_bb-mod.pdf -> Tipo: F, Polegada: 15, PartNumber: A1B2, Versão: bb, Sufixo: -mod
    padrao = r"^(F|FA|FD)(\d+)-([A-Za-z0-9]{4})_([a-z]{2})(-mod|-dwg|-tor-usi|-usi)?\.(pdf|dwg)$"
    match = re.match(padrao, filename)
    
    if match:
        tipo_pref = match.group(1)
        polegada = match.group(2)
        part_number = match.group(3)
        versao_nova = match.group(4)
        sufixo = match.group(5) if match.group(5) else "Principal"
        
        tipo_map = {"F": "F (Roda)", "FA": "FA (Aro)", "FD": "FD (Disco)"}
        tipo_completo = tipo_map[tipo_pref]
        
        st.success("✅ Nome do arquivo validado com sucesso pelas regras de engenharia!")
        
        # Criando colunas para mostrar o que o sistema leu do arquivo
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Tipo de Componente", tipo_completo)
        c2.metric("Polegada", f"{polegada}\"")
        c3.metric("Part-Number", part_number)
        c4.metric("Versão Detectada", versao_nova.upper())
        
        if st.button("Confirmar Upload e Atualizar Revisões"):
            # 1. Procurar se existem versões antigas deste mesmo Part Number diferentes da nova versão
            for doc in st.session_state.pdm_db:
                if doc["part_number"] == part_number and doc["versao"] != versao_nova and doc["status"] == "Ativo":
                    doc["status"] = "Descancel"
            
            # 2. Inserir o novo documento ativo
            novo_doc = {
                "part_number": part_number,
                "tipo": tipo_completo,
                "polegada": polegada,
                "versao": versao_nova,
                "sufixo": sufixo,
                "arquivo": filename,
                "status": "Ativo"
            }
            st.session_state.pdm_db.append(novo_doc)
            st.balloons()
            st.success(f"Arquivo {filename} adicionado. Versões anteriores migradas para Descancel!")
    else:
        st.error("❌ Erro de Nomenclatura! O arquivo não segue o padrão exigido (Ex: F15-A1B2_aa-mod.pdf)")

st.markdown("---")

# --- EXIBIÇÃO DOS DADOS (CÉREBRO DO SITE) ---
tab_ativos, tab_descancel = st.tabs(["🟢 Versões Ativas (Engenharia / Fábrica)", "🔴 Histórico (Descancel)"])

df_total = pd.DataFrame(st.session_state.pdm_db)

with tab_ativos:
    st.subheader("Desenhos Liberados para Produção")
    df_ativos = df_total[df_total["status"] == "Ativo"]
    if not df_ativos.empty:
        # Agrupando por part-number para gerar aquela visualização em blocos limpa
        for pn, grupo in df_ativos.groupby("part_number"):
            with st.expander(f"📦 Part-Number: {pn} | {grupo['tipo'].iloc[0]} - {grupo['polegada'].iloc[0]}''"):
                st.write("**Arquivos e Variáveis Disponíveis na Versão Atual:**")
                for _, row in grupo.iterrows():
                    st.write(f"📄 **{row['sufixo']}** (Versão: `{row['versao']}`) -> Arquivo: `{row['arquivo']}`")
    else:
        st.write("Nenhum desenho ativo cadastrado.")

with tab_descancel:
    st.subheader("Arquivo Morto / Versões Substituídas")
    df_inativos = df_total[df_total["status"] == "Descancel"]
    if not df_inativos.empty:
        st.dataframe(df_inativos[["part_number", "tipo", "polegada", "versao", "sufixo", "arquivo"]], use_container_width=True)
    else:
        st.info("Nenhum arquivo histórico ou obsoleto no momento.")
