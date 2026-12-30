export const FAQ_GROUPS = [
  {
    title: "Concept and scope",
    items: [
      {
        q: "What is I-STEM Repair?",
        a: "I-STEM Repair is a digital discovery and contact platform connecting institutions with available components or spare parts for specific scientific and R&D equipment to institutions requiring them. The platform starts with the parent equipment, then matches components based on recorded technical details.",
      },
      {
        q: "Why was I-STEM Repair created?",
        a: "Scientific instruments sometimes become non-operational due to one failed component, even when the remaining equipment is usable. Other institutions may have reusable components from surplus or retired systems. I-STEM Repair makes those resources and requirements discoverable to support responsible reuse and protect research investments.",
      },
      {
        q: "Does I-STEM Repair repair scientific equipment?",
        a: "No. I-STEM Repair does not undertake repairs, maintenance, installation, calibration or servicing. Institutions must independently arrange any assessment or repair.",
      },
      {
        q: "Does I-STEM Repair recommend a component, supplier or institution?",
        a: "No. Automated matches compare recorded equipment and component information. An exact recorded-detail or potential match is not a recommendation, endorsement, technical certification or guarantee.",
      },
      {
        q: "Does I-STEM Repair own or stock equipment or parts?",
        a: "No. Listings are submitted by participating users. I-STEM Repair does not take possession, custody or ownership of the items.",
      },
      {
        q: "Does I-STEM Repair act as a procurement portal or managed marketplace?",
        a: "No. It provides listing, discovery and consent-based contact infrastructure. It does not conduct tenders, issue purchase orders, administer asset disposal, or buy and sell on behalf of institutions. Institutions must use their applicable procurement and disposal processes independently.",
      },
      {
        q: "Is I-STEM Repair intended to reduce expenditure?",
        a: "Yes, by making potentially reusable components discoverable before new equipment or spares are procured. Actual savings depend on the suitability of the component, cost of restoration and institutional approvals; I-STEM Repair does not guarantee savings.",
      },
    ],
  },
  {
    title: "Registration and dual-role participation",
    items: [
      {
        q: "Who can use I-STEM Repair?",
        a: "Authorised representatives of eligible academic institutions, research organisations, laboratories and other eligible institutions may participate according to the approved registration guidelines.",
      },
      {
        q: "Can researchers, students or staff register independently?",
        a: "Participation is institutional. Users must be authorised to act for their institution and follow its internal procedures. The approved eligibility guidelines govern who may register.",
      },
      {
        q: "Can I list components and also request components from the same account?",
        a: "Yes. An institution may act as both a provider and a requester through the same account. There is no need to create separate supply-side and demand-side accounts.",
      },
      {
        q: "What does email or mobile OTP verification establish?",
        a: "It confirms access to that email address or mobile number at the time of verification. It does not establish the user's legal identity, authority to represent an institution, asset ownership or reliability.",
      },
      {
        q: "Is my institution or equipment certified when my account or listing is accepted?",
        a: "No. Account and listing checks are limited to basic platform checks; they are not certification, identity or ownership verification, a technical inspection, or endorsement.",
      },
      {
        q: "How can I register or sign in?",
        a: "Select Register on the website, complete the required account and verification steps, then use Sign In to access your account. Official platform support contacts will be published when they are approved.",
      },
    ],
  },
  {
    title: "Supply and demand",
    items: [
      {
        q: "What can be listed on the supply side?",
        a: "Reusable scientific equipment components from eligible surplus, retired, damaged or partially operational instruments, subject to the listing guidelines. Examples include chillers, pumps, detectors, optical assemblies, controllers and power supply units where lawful and suitable for reuse.",
      },
      {
        q: "Can a single instrument have multiple components listed or required?",
        a: "Yes. Supply and demand records are organised around the parent equipment. Each available or required component has its own name, identifiers, specifications, quantity and condition information and is independently matchable.",
      },
      {
        q: "Can an institution list components from a damaged instrument?",
        a: "Yes, where permitted, if the component is potentially reusable and its actual known condition, limitations and testing status are clearly disclosed. A damaged parent instrument does not establish that any particular component is functional.",
      },
      {
        q: "Can I list a complete instrument for sale?",
        a: "I-STEM Repair is designed around component discovery associated with parent equipment. Listing a complete instrument as a transferable item is permitted only if the applicable platform scope specifically allows this.",
      },
      {
        q: "What information should I provide for a supply listing?",
        a: "Provide the parent equipment name/category, make, equipment model and serial number where applicable; then the component name, component manufacturer/model, OEM part number, specifications, quantity, declared physical and operational condition, photographs, permitted documents, transfer terms, limitations and invoice/procurement reference where available and appropriate.",
      },
      {
        q: "What should I provide on the demand side?",
        a: "Provide the equipment name/category, equipment make, model and serial number where applicable; then the required component name, manufacturer/model, OEM part number where available, specifications, required quantity, acceptable condition, permitted supporting documents/photos and remarks. Multiple components can be added to the same equipment.",
      },
      {
        q: "How do equipment model, component model and OEM part number differ?",
        a: "The equipment model identifies the parent instrument; the component model identifies the specific part or assembly; an OEM part number identifies a manufacturer's part. Record each separately. A serial number generally identifies an individual unit and is not a substitute for a model or part number.",
      },
      {
        q: "What if a part number or technical specification is unavailable?",
        a: "Enter accurate information you have and mark missing details as unknown/not provided where the form permits. Missing necessary comparison information can result in a potential or insufficient-information status, not a claim of an exact match.",
      },
      {
        q: "Can an untested component be listed?",
        a: "Only if the listing guidelines permit it and its status is clearly disclosed as untested or unknown. Do not claim functionality without an adequate basis. The receiving party must independently evaluate it.",
      },
      {
        q: "Can I list a discontinued or obsolete model?",
        a: "Yes, if the listing is permitted and its status is accurately disclosed. I-STEM Repair can help discover components that may otherwise be difficult to locate.",
      },
      {
        q: "What if a component is no longer available or my requirement changes?",
        a: "Update, close or withdraw the relevant listing using the available account controls so other users are not misled.",
      },
    ],
  },
  {
    title: "Automated matches and contact requests",
    items: [
      {
        q: "How are matches identified?",
        a: "The portal compares submitted records beginning with the same equipment type and the specific component. It does not inspect any item, certify data or assess actual compatibility.",
      },
      {
        q: "Why must the equipment be identified before the component?",
        a: "Components with similar names may serve different instruments, manufacturers, models or configurations. The equipment-first hierarchy makes candidate discovery more relevant and avoids treating a generic spare-part name as an exact match.",
      },
      {
        q: "If I need a chiller for XRD, will a chiller listed for NMR or SEM be an exact match?",
        a: "No. A component from a different equipment type is not treated as an automatic exact match simply because its name is the same. Cross-equipment suitability requires independent technical verification.",
      },
      {
        q: "What are the match classifications?",
        a: "Exact recorded-detail match means configured recorded fields correspond; potential match requiring technical verification means relevant information corresponds but some details need independent assessment; insufficient information means the submitted records lack the information needed to establish a match. None is certification of compatibility.",
      },
      {
        q: "What if the recorded technical specifications differ or the available quantity is lower than required?",
        a: "A known essential discrepancy or quantity shortfall cannot be represented as a complete exact match. The parties must confirm actual specifications and availability independently.",
      },
      {
        q: "Can one supply component match several demand listings?",
        a: "Yes. An available component associated with its parent equipment can show multiple corresponding demand-side component records, subject to equipment-first matching and the recorded technical details.",
      },
      {
        q: "Can one demand component show several supply matches?",
        a: "Yes. A requirement can show multiple potential supply components associated with the same equipment type, with their own recorded identifiers and technical details. The requester chooses whom to contact.",
      },
      {
        q: "Where can I see my listings, matches and contact requests?",
        a: "Sign in to the institutional account. View your parent equipment records and individual supply or demand components, potential matches, sent and received contact requests, and permitted contact details after acceptance.",
      },
      {
        q: "Does an exact recorded-detail match guarantee compatibility?",
        a: "No. Exact recorded-detail match means the configured submitted comparison fields correspond. It does not guarantee fit, functionality, safety, availability, authenticity or actual compatibility. Qualified personnel must independently evaluate the component before proceeding.",
      },
      {
        q: "What if there is no match?",
        a: "No relevant listing has been identified at that time. Keep details accurate and check again as listings change. I-STEM Repair does not promise availability or a response.",
      },
      {
        q: "How can I contact another institution?",
        a: "For a demand-side match, send a contact request to the providing institution. The providing institution can accept or reject the request. Only after acceptance does the requesting account gain access to the authorised contact details. The two institutions then interact directly.",
      },
      {
        q: "Does accepting a contact request commit me to giving or buying a component?",
        a: "No. It only permits the specified contact disclosure. It is not a reservation, order, procurement approval, agreement to sell or confirmation of any transfer.",
      },
      {
        q: "Can I refuse a contact request or decide not to proceed?",
        a: "Yes. You may decline the contact request or decide independently not to pursue an arrangement, subject to any obligations you have separately agreed outside the platform.",
      },
      {
        q: "Can I contact more than one match?",
        a: "Yes. A requesting institution may send contact requests to multiple potential supplying institutions where the workflow permits. Each provider independently decides whether to disclose contact information. Do not send unsolicited or abusive requests.",
      },
      {
        q: "Are contact details public?",
        a: "Contact details protected by the contact-request workflow are disclosed only to authorised requesting accounts after acceptance. Other listing or institutional information is displayed according to the privacy notice and visibility settings. Do not share received contact details beyond the relevant purpose.",
      },
    ],
  },
  {
    title: "Current portal features",
    items: [
      {
        q: "Does the portal automatically provide a complete list of components for every equipment model?",
        a: "No. Institutions enter equipment and component details. Where this portal already knows an instrument, it can show spare-part names recorded for that instrument. That list is not a compatibility certificate, and there is no comprehensive master repository covering every model.",
      },
      {
        q: "Does I-STEM Repair use AI or LLMs to determine technical compatibility?",
        a: "No. A model may help check an unknown instrument name or review a submitted listing. It does not certify technical compatibility, recommend a part, or extract manuals into a verified catalogue.",
      },
      {
        q: "What may be introduced later?",
        a: "A validated repository of equipment makes, models, components, part numbers, specifications and manufacturer-documented information may be explored later. Future model-specific component selection and AI-assisted documentation structuring are proposed, not a current promise.",
      },
      {
        q: "Can information generated by AI be used directly to guarantee that a component fits?",
        a: "No. Any future AI-assisted extraction must be reviewed and validated against appropriate source documentation before repository inclusion or use in matching. A repository or machine-generated result does not guarantee actual compatibility, safety or performance.",
      },
    ],
  },
  {
    title: "Transfers, donation, sale and costs",
    items: [
      {
        q: "Can a component be donated or transferred free of charge?",
        a: "Yes, where permitted by applicable rules and approved by the institutions. I-STEM Repair does not authorise donations or transfer ownership.",
      },
      {
        q: "Can a component be offered for a price?",
        a: "The parties may agree on a lawful sale or cost recovery where their institutional rules permit. Pricing, valuation, taxes, approvals and terms are independently determined by them.",
      },
      {
        q: "Does I-STEM Repair determine or negotiate prices?",
        a: "No. Any price or other consideration is decided by the institutions. I-STEM Repair neither values assets nor advises on the fairness of prices.",
      },
      {
        q: "Does I-STEM Repair collect, hold or transfer exchange payments?",
        a: "No. I-STEM Repair does not operate a payment, escrow, refund or financial settlement mechanism for arrangements between institutions. Use your institution's authorised payment channels after due diligence.",
      },
      {
        q: "Does I-STEM Repair issue an invoice, receipt or asset-transfer certificate?",
        a: "No. Relevant financial documents, invoices, receipts, approvals, transfer deeds and asset register entries must be arranged and kept by the institutions. Platform contact records are not official proof of transfer.",
      },
      {
        q: "Can a government-funded asset be donated, sold or transferred through a connection made on I-STEM Repair?",
        a: "Only if the institution has lawful authority and follows applicable financial, procurement, disposal, grant, valuation and asset transfer requirements. A listing or contact acceptance cannot replace any mandatory tender, auction, competent-authority approval or other procedure.",
      },
      {
        q: "Who is responsible for packing, transportation and insurance?",
        a: "The parties independently agree and arrange these matters, including costs, risk and appropriate handling, in accordance with applicable requirements.",
      },
      {
        q: "Who determines ownership and when it transfers?",
        a: "The institutions are responsible for verifying title, authority, restrictions and the legal transfer arrangements. I-STEM Repair neither verifies ownership nor transfers title.",
      },
    ],
  },
  {
    title: "Technical, safety and assurances",
    items: [
      {
        q: "Does I-STEM Repair physically inspect, test or certify components?",
        a: "No. All condition statements come from users. Basic listing checks do not amount to technical evaluation, physical inspection, authentication or certification.",
      },
      {
        q: "Who verifies compatibility and suitability?",
        a: "The receiving institution, with appropriately qualified technical personnel and OEM guidance where needed, must verify the equipment configuration, component make/model, actual part number, relevant technical specifications, interfaces, quantity, condition and safe use. The supplying institution must accurately disclose information and known limitations. I-STEM does not undertake the verification.",
      },
      {
        q: "Who is responsible for installation, servicing and calibration?",
        a: "The participating institutions independently arrange all necessary qualified technical assessment, installation, testing, calibration, validation and ongoing maintenance.",
      },
      {
        q: "Does I-STEM Repair provide a warranty or repair guarantee?",
        a: "No. I-STEM Repair does not warrant equipment, components, compatibility, supply, performance, safety or restoration outcomes. Any assurance or warranty must be independently agreed by the parties or arise under applicable law.",
      },
      {
        q: "Can reuse affect an OEM warranty, calibration or service agreement?",
        a: "It may. Institutions should assess the OEM's requirements and the implications for maintenance agreements, accreditation, calibration, certification and safe operation before proceeding.",
      },
      {
        q: "Can hazardous, contaminated, radioactive or regulated items be listed?",
        a: "Only items permitted by I-STEM Repair's approved listing rules and applicable law may be listed. If an item is prohibited or cannot be handled or transferred lawfully and safely, do not list it. Restricted categories stay excluded unless a compliant workflow has been approved.",
      },
      {
        q: "Does a successful contact guarantee that the equipment will be restored?",
        a: "No. Availability, approval, compatibility, condition, repair feasibility and final outcomes are outside I-STEM Repair's control.",
      },
    ],
  },
  {
    title: "Disputes, privacy and support",
    items: [
      {
        q: "What if the component is not as described or the other institution does not fulfil an agreement?",
        a: "Raise the matter directly with the other institution and follow your applicable institutional or legal remedies. I-STEM Repair does not determine the merits of transaction disputes, arrange refunds, or provide buyer/seller protection. Report suspected misleading or unlawful platform content through Report a Concern.",
      },
      {
        q: "What if I suspect a fraudulent listing or misuse of contact information?",
        a: "Do not proceed with an arrangement. Report the concern through Report a Concern and, where appropriate, inform your institution and competent authorities. I-STEM Repair may take platform-level action under its policies and applicable law; this is not transaction mediation or an assurance of recovery.",
      },
      {
        q: "What happens to my information on I-STEM Repair?",
        a: "Account, listing and contact-request information is processed as described in the Privacy Notice. Protected contact fields are disclosed through the accepted request mechanism. Do not include unrelated personal data or confidential information in listings.",
      },
      {
        q: "Can I-STEM Repair share information with authorities?",
        a: "Information may be disclosed where required or otherwise lawfully permitted, including in response to valid legal obligations. See the Privacy Notice for details.",
      },
      {
        q: "What kind of support does I-STEM Repair provide?",
        a: "Platform technical support covers software-related issues such as registration, OTP, sign-in, listing submission, match display or contact-request functionality. It does not cover equipment assessment, commercial terms, repair, payments or transaction disputes. Platform grievances and safety or security reports are handled in accordance with applicable policies and law.",
      },
      {
        q: "How can I reach the I-STEM Repair team?",
        a: "Official technical-support and reporting contacts will be published in the website footer when they are approved. Do not use a support channel as a substitute for contacting a matched institution.",
      },
      {
        q: "What if I have questions about the Terms of Use or Privacy Notice?",
        a: "Consult the published draft policies and the designated platform policy or grievance contact when that contact is published. For questions about your institution's asset transfer or procurement rules, consult your institution's authorised officials.",
      },
    ],
  },
];
