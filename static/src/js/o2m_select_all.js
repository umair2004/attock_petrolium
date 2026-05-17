/** @odoo-module **/

console.log("O2M Select All JS Loaded ✅");


import { EditableList } from "@web/views/fields/editable_list/editable_list";

patch(EditableList.prototype, {
    mounted() {
        super.mounted();
        console.log("EditableList Mounted for wizard");
        this._addHeaderCheckbox();
    },

    _addHeaderCheckbox() {
        console.log("Trying to add Select All checkbox...");
        // similar logic as before, just target this.el
    }
});


//
// import { ListRenderer } from "@web/views/list/list_renderer";
// import { patch } from "@web/core/utils/patch";
//
// patch(ListRenderer.prototype, {
//
//     mounted() {
//         super.mounted();
//         console.log("Renderer Mounted 🚀");
//         this._addHeaderCheckbox();
//     },
//
//     patched() {
//         super.patched();
//         this._addHeaderCheckbox();
//     },
//
//     _addHeaderCheckbox() {
//         console.log("Adding Select All checkbox for model:", this.props.list.model);
//         if (!this.el) return;
//
//         // Only target your specific list using field name
//         if (!this.props.list || this.props.list.model !== "sale.order.tasks.wizard.line") {
//             return;
//         }
//
//         const headerRow = this.el.querySelector("thead tr");
//         if (!headerRow) return;
//
//         if (headerRow.querySelector(".o_select_all_checkbox")) return;
//
//         const firstTh = headerRow.querySelector("th");
//         if (!firstTh) return;
//
//         const checkbox = document.createElement("input");
//         checkbox.type = "checkbox";
//         checkbox.classList.add("o_select_all_checkbox");
//
//         checkbox.addEventListener("click", (ev) => {
//             const checked = ev.target.checked;
//
//             this.props.list.records.forEach(record => {
//                 record.update({ selected: checked });
//             });
//         });
//
//         firstTh.innerHTML = "";
//         firstTh.appendChild(checkbox);
//     }
//
// });