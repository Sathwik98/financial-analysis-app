import streamlit as st
import pandas as pd
from utils.state import init_session_state
from utils.rules_store import load_rules, save_user_rules, get_all_categories
from core.categorizer import recategorize

init_session_state()

st.title("⚙️ Rules Manager")
st.markdown("Manage keyword rules for automatic transaction categorization.")

all_categories = get_all_categories()

# Load current rules
if st.session_state.get("rules") is None:
    st.session_state["rules"] = load_rules()

rules = st.session_state["rules"]

# ---- ADD NEW RULE ----
st.subheader("Add New Rule")

with st.form("add_rule_form"):
    cols = st.columns([3, 2, 2, 1])
    with cols[0]:
        new_keyword = st.text_input("Keyword", placeholder="e.g. NETFLIX")
    with cols[1]:
        new_category = st.selectbox("Category", all_categories)
    with cols[2]:
        new_match_type = st.selectbox("Match Type", ["contains", "starts_with", "exact"])
    with cols[3]:
        new_priority = st.number_input("Priority", min_value=1, max_value=999, value=50)

    add_submitted = st.form_submit_button("➕ Add Rule", type="primary")

    if add_submitted:
        if not new_keyword.strip():
            st.error("Keyword cannot be empty.")
        else:
            # Load user rules (not merged rules)
            from utils.rules_store import USER_RULES_PATH
            import json
            user_rules = json.loads(USER_RULES_PATH.read_text(encoding="utf-8")) if USER_RULES_PATH.exists() else []

            new_rule = {
                "keyword": new_keyword.strip().upper(),
                "category": new_category,
                "match_type": new_match_type,
                "priority": int(new_priority),
                "source": "user",
            }
            user_rules.append(new_rule)
            save_user_rules(user_rules)

            # Reload merged rules
            st.session_state["rules"] = load_rules()
            st.success(f"Added rule: '{new_keyword.upper()}' → {new_category}")
            st.rerun()

# ---- VIEW ALL RULES ----
st.divider()
st.subheader("All Rules")

# Separate default and user rules for display
from utils.rules_store import DEFAULT_RULES_PATH, USER_RULES_PATH
import json
default_rules_list = json.loads(DEFAULT_RULES_PATH.read_text(encoding="utf-8"))
user_rules_list = json.loads(USER_RULES_PATH.read_text(encoding="utf-8")) if USER_RULES_PATH.exists() else []

tab1, tab2 = st.tabs([f"Default Rules ({len(default_rules_list)})", f"User Rules ({len(user_rules_list)})"])

with tab1:
    if default_rules_list:
        default_df = pd.DataFrame(default_rules_list)[["keyword", "category", "match_type", "priority"]]
        default_df = default_df.sort_values("priority").reset_index(drop=True)
        st.dataframe(default_df, use_container_width=True, hide_index=True)
    else:
        st.info("No default rules.")

with tab2:
    if user_rules_list:
        user_df = pd.DataFrame(user_rules_list)
        # Show only relevant columns
        show_cols = [c for c in ["keyword", "category", "match_type", "priority"] if c in user_df.columns]
        user_df = user_df[show_cols].sort_values("priority").reset_index(drop=True)

        st.dataframe(user_df, use_container_width=True, hide_index=True)

        # Delete rule
        st.markdown("**Delete a user rule:**")
        keywords_to_delete = [r.get("keyword", "") for r in user_rules_list]
        rule_to_delete = st.selectbox(
            "Select rule to delete",
            ["Select..."] + keywords_to_delete,
            key="delete_rule_select",
        )
        if rule_to_delete != "Select..." and st.button("🗑️ Delete Selected Rule", type="secondary"):
            updated = [r for r in user_rules_list if r.get("keyword", "") != rule_to_delete]
            save_user_rules(updated)
            st.session_state["rules"] = load_rules()
            st.success(f"Deleted rule for '{rule_to_delete}'.")
            st.rerun()
    else:
        st.info("No user rules yet. Add a rule above.")

# ---- RE-CATEGORIZE ----
if st.session_state.get("categorized_df") is not None:
    st.divider()
    st.subheader("Apply Rule Changes")
    st.markdown("Re-categorize all transactions using the current rules. Manual category overrides will be preserved.")

    if st.button("🔄 Re-categorize Transactions", type="primary"):
        with st.spinner("Re-categorizing..."):
            current_df = st.session_state["categorized_df"]
            rules = st.session_state["rules"]
            updated_df = recategorize(current_df, rules)
            st.session_state["categorized_df"] = updated_df

            cat_counts = updated_df["Category"].value_counts()
            uncategorized = int(cat_counts.get("Uncategorized", 0))
            st.success(f"Re-categorized {len(updated_df)} transactions. Uncategorized: {uncategorized}")
