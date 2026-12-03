import { defineCustomElement } from 'vue'
import OracleElement from './OracleElement.vue'

// <rsl-oracle> floats the jar at the bottom right of the website and the docs; clicking it opens the cabinet.
customElements.define('rsl-oracle', defineCustomElement(OracleElement))
