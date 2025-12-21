import streamlit as st
import pandas as pd

# --- Page Configuration ---
st.set_page_config(page_title="Cell-Free Calculator", page_icon="🧬")

st.title("🧬 Cell-Free Reaction Calculator")
st.markdown("""
This tool calculates the required volumes for a cell-free expression system setup.
**Formula:** C1V1 = C2V2 based on ssRNA molecular weight (340.5 Da/base).
""")

# --- Sidebar: User Inputs ---
st.sidebar.header("Reaction Parameters")

# 1. Get RNA Concentration
rna_conc_ng_ul = st.sidebar.number_input(
    "RNA Concentration (ng/µL)", 
    min_value=0.0, 
    value=100.0, 
    step=1.0,
    help="Enter the concentration from your Nanodrop/Qubit."
)

# 2. Get RNA Size
rna_size_kb = st.sidebar.number_input(
    "RNA Size (kb)", 
    min_value=0.0, 
    value=1.000, 
    step=0.001,
    format="%.3f"
)

# 3. Get Final Volume
final_vol_ul = st.sidebar.number_input(
    "Final Reaction Volume (µL)", 
    min_value=1.0, 
    value=50.0, 
    step=1.0
)

# --- Constants & Targets ---
MW_PER_BASE = 340.5
TARGET_RNA_NM = 75.0

# Reagent Targets
# Format: {Name: [Target_M, Stock_M, Display_Unit]}
TARGETS = {
    "MgCl2":              {"target": 0.0009, "stock": 0.05, "unit": "mM"}, # 0.9mM / 50mM
    "HEPES":              {"target": 0.015,  "stock": 1.0,  "unit": "M"},  # 15mM / 1M
    "KCl":                {"target": 0.09,   "stock": 2.0,  "unit": "M"},  # 90mM / 2M
    "Creatine Phosphate": {"target": 0.02,   "stock": 1.0,  "unit": "M"},  # 20mM / 1M
    "PEG 8000":           {"target": 1.0,    "stock": 15.0, "unit": "%"}   # 1% / 15%
}

# --- Logic / Calculation ---
if st.sidebar.button("Calculate Volumes"):
    if rna_size_kb > 0 and final_vol_ul > 0:
        
        # 1. Calculate RNA Molarity (C1)
        # MW = Size(kb) * 1000 * 340.5
        total_mw = rna_size_kb * 1000 * MW_PER_BASE
        
        # Conc (g/L) = ng/uL * 0.001
        conc_g_L = rna_conc_ng_ul * 0.001
        
        # Molarity (nM) = (g/L / MW) * 10^9
        molarity_M = conc_g_L / total_mw
        rna_c1_nm = molarity_M * 1_000_000_000
        
        # 2. Calculate RNA Volume (V1 = C2*V2 / C1)
        if rna_c1_nm > 0:
            vol_rna = (TARGET_RNA_NM * final_vol_ul) / rna_c1_nm
        else:
            vol_rna = 0

        # 3. Calculate Reagents
        results = []
        
        # Add RNA Row
        results.append({
            "Component": "RNA Template",
            "Stock Conc": f"{rna_c1_nm:.1f} nM",
            "Target Conc": f"{TARGET_RNA_NM} nM",
            "Volume (µL)": vol_rna
        })

        vol_reagents_sum = vol_rna

        for name, data in TARGETS.items():
            # Vol = (Target / Stock) * Final_Vol
            # Note: Since we stored everything in Molar (or %), ratio is direct
            vol = (data['target'] / data['stock']) * final_vol_ul
            
            # Formatting for display
            if name == "MgCl2":
                # Exception 1: MgCl2 (Show both in mM)
                s_disp = f"{data['stock']*1000:.0f} mM"
                t_disp = f"{data['target']*1000:.1f} mM"
            
            elif data['unit'] == '%':
                # Exception 2: PEG (Show in %)
                s_disp = f"{data['stock']:.0f}%"
                t_disp = f"{data['target']:.0f}%"
            
            else:
                # Standard Rule: Stock in M, Target in mM
                # (Applied to HEPES, KCl, Creatine Phosphate)
                s_disp = f"{data['stock']:.1f} M"        # Stock as Molar
                t_disp = f"{data['target']*1000:.1f} mM" # Target as millimolar

            vol_reagents_sum += vol
            results.append({
                "Component": name,
                "Stock Conc": s_disp,
                "Target Conc": t_disp,
                "Volume (µL)": vol
            })

        # 4. Calculate Lysate (Remainder)
        vol_lysate = final_vol_ul - vol_reagents_sum
        lysate_perc = (vol_lysate / final_vol_ul) * 100

        results.append({
            "Component": "Cell Lysate (Fill)",
            "Stock Conc": "N/A",
            "Target Conc": "Remainder",
            "Volume (µL)": vol_lysate
        })

        # --- Display ---
        df = pd.DataFrame(results)
        
        st.subheader(f"Pipetting Scheme ({final_vol_ul} µL Total)")
        
        # Display as a clean table
        st.dataframe(
            df.style.format({"Volume (µL)": "{:.2f}"}), 
            use_container_width=True,
            hide_index=True
        )

        # Warnings
        if vol_lysate < 0:
            st.error(f"⚠️ **Impossible!** You need {vol_reagents_sum:.3f} µL of reagents, but total volume is only {final_vol_ul} µL.")
        elif lysate_perc < 30:
            st.warning(f"⚠️ **Low Lysate Volume:** Only {lysate_perc:.1f}% lysate. Protein yield may be low.")
        else:
            st.success(f"✅ **Ready to Mix.** Lysate content: {lysate_perc:.1f}%")

    else:
        st.error("Please ensure RNA size and Volume are greater than 0.")
else:
    st.info("👈 Enter your parameters in the sidebar to start.")