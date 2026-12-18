"""Curated seed dictionary of common food ingredients, E-numbers, and INS codes."""

import re

SEED_KNOWLEDGE: dict[str, dict[str, str]] = {
    "sugar": {
        "display_name": "Sugar (Sucrose)",
        "category": "sweetener",
        "explanation": "Refined sweetening carbohydrate extracted from sugarcane or sugar beets, used for sweetness, browning, and texture.",
        "health_concerns": "High intake of added sugars contributes to weight gain, blood glucose spikes, dental caries, and metabolic risk.",
    },
    "high fructose corn syrup": {
        "display_name": "High Fructose Corn Syrup (HFCS)",
        "category": "sweetener",
        "explanation": "Liquid sweetener made from corn starch where part of the glucose is converted to fructose.",
        "health_concerns": "Excessive consumption is linked to elevated triglycerides, fatty liver risk, and insulin resistance.",
    },
    "maltodextrin": {
        "display_name": "Maltodextrin",
        "category": "thickener / filler",
        "explanation": "Easily digestible starch-derived polysaccharide used as a bulking agent, carrier for flavors, or thickener.",
        "health_concerns": "Has a very high glycemic index (~85-105), causing rapid blood sugar spikes.",
    },
    "palm oil": {
        "display_name": "Palm Oil",
        "category": "fat / oil",
        "explanation": "Vegetable oil derived from oil palm fruit, widely used for crispiness and shelf stability.",
        "health_concerns": "High in saturated fat (~50%), which can raise LDL cholesterol when consumed frequently.",
    },
    "palmolein": {
        "display_name": "Palmolein Oil",
        "category": "fat / oil",
        "explanation": "Liquid fraction obtained from refining palm oil, commonly used for frying snacks.",
        "health_concerns": "Contains notable saturated fat; repeated high-heat frying can produce oxidized lipids.",
    },
    "partially hydrogenated vegetable oil": {
        "display_name": "Partially Hydrogenated Vegetable Oil",
        "category": "trans fat",
        "explanation": "Chemically hardened vegetable fat used to extend shelf life and create flaky or creamy textures.",
        "health_concerns": "Primary industrial source of artificial trans fats, strongly linked to heart disease.",
    },
    "salt": {
        "display_name": "Salt (Sodium Chloride)",
        "category": "seasoning / preservative",
        "explanation": "Mineral seasoning that enhances flavor and inhibits microbial spoilage.",
        "health_concerns": "Excess sodium intake raises blood pressure and cardiovascular risk.",
    },
    "wheat flour": {
        "display_name": "Wheat Flour",
        "category": "grain / base",
        "explanation": "Powder milled from wheat kernels forming the structural base of baked and fried snacks.",
        "health_concerns": "Contains gluten; unsafe for celiac disease or wheat allergy. Refined versions are lower in fibre.",
    },
    "maida": {
        "display_name": "Refined Wheat Flour (Maida)",
        "category": "grain / base",
        "explanation": "Finely milled, bleached wheat flour with bran and germ removed.",
        "health_concerns": "Low in dietary fibre and micronutrients; causes faster blood glucose rises than whole wheat.",
    },
    "soy lecithin": {
        "display_name": "Soy Lecithin (E322)",
        "category": "emulsifier",
        "explanation": "Phospholipid mixture extracted from soybeans that keeps oil and water/cocoa blended smoothly.",
        "health_concerns": "Derived from soy (a major allergen), though generally recognized as safe in small amounts.",
    },
    "e322": {
        "display_name": "Lecithins (E322 / INS 322)",
        "category": "emulsifier",
        "explanation": "Natural emulsifier (usually from soy or sunflower) that prevents separation in chocolate and baked goods.",
        "health_concerns": "Safe for most people; check source if allergic to soy or eggs.",
    },
    "e330": {
        "display_name": "Citric Acid (E330 / INS 330)",
        "category": "acidity regulator",
        "explanation": "Weak organic acid naturally found in citrus fruits, used to add tartness and preserve freshness.",
        "health_concerns": "Generally safe; very high acidic beverage intake can erode tooth enamel over time.",
    },
    "citric acid": {
        "display_name": "Citric Acid (E330)",
        "category": "acidity regulator",
        "explanation": "Organic acid used for tangy flavor, pH control, and antioxidant preservation.",
        "health_concerns": "Generally safe in food quantities.",
    },
    "e300": {
        "display_name": "Ascorbic Acid / Vitamin C (E300 / INS 300)",
        "category": "antioxidant",
        "explanation": "Vitamin C added to prevent browning and oxidation in juices and packaged foods.",
        "health_concerns": "Safe and nutritionally beneficial.",
    },
    "e211": {
        "display_name": "Sodium Benzoate (E211 / INS 211)",
        "category": "preservative",
        "explanation": "Synthetic preservative that stops mold, yeast, and bacteria growth in acidic drinks and sauces.",
        "health_concerns": "May trigger mild sensitivity in some individuals; avoid combining with vitamin C under high heat/light (benzene risk).",
    },
    "sodium benzoate": {
        "display_name": "Sodium Benzoate (E211)",
        "category": "preservative",
        "explanation": "Antimicrobial preservative commonly used in sodas, pickles, and condiments.",
        "health_concerns": "Approved within limits, though some people prefer minimizing synthetic preservatives.",
    },
    "e202": {
        "display_name": "Potassium Sorbate (E202 / INS 202)",
        "category": "preservative",
        "explanation": "Mild preservative effective against molds and yeasts in cheese, baked goods, and dips.",
        "health_concerns": "Low toxicity and widely considered one of the gentler food preservatives.",
    },
    "e621": {
        "display_name": "Monosodium Glutamate / MSG (E621 / INS 621)",
        "category": "flavour enhancer",
        "explanation": "Sodium salt of glutamic acid that boosts savory (umami) flavor in soups, chips, and noodles.",
        "health_concerns": "Safe for the general population within normal diet; contributes slightly to total sodium intake.",
    },
    "monosodium glutamate": {
        "display_name": "Monosodium Glutamate / MSG (E621)",
        "category": "flavour enhancer",
        "explanation": "Savory umami flavor enhancer used in seasoned snacks and instant noodles.",
        "health_concerns": "Generally safe; a small subset of individuals report temporary sensitivity to large doses.",
    },
    "e950": {
        "display_name": "Acesulfame Potassium (E950 / INS 950)",
        "category": "sweetener",
        "explanation": "Calorie-free artificial sweetener roughly 200 times sweeter than sugar, often blended with sucralose or aspartame.",
        "health_concerns": "Approved within ADI limits; ongoing research debates long-term gut microbiome effects of non-nutritive sweeteners.",
    },
    "e951": {
        "display_name": "Aspartame (E951 / INS 951)",
        "category": "sweetener",
        "explanation": "Low-calorie artificial sweetener used in diet beverages and sugar-free gums.",
        "health_concerns": "Unsafe for people with phenylketonuria (PKU) due to phenylalanine content.",
    },
    "e955": {
        "display_name": "Sucralose (E955 / INS 955)",
        "category": "sweetener",
        "explanation": "Zero-calorie chlorinated sugar derivative ~600 times sweeter than sucrose.",
        "health_concerns": "Approved within daily intake limits; high-heat baking with sucralose is discouraged.",
    },
    "e102": {
        "display_name": "Tartrazine / Yellow 5 (E102 / INS 102)",
        "category": "colour",
        "explanation": "Synthetic lemon-yellow food dye used in candies, beverages, and snacks.",
        "health_concerns": "Must carry a hyperactivity warning in the EU; may trigger allergic-like reactions in aspirin-sensitive individuals.",
    },
    "e110": {
        "display_name": "Sunset Yellow FCF (E110 / INS 110)",
        "category": "colour",
        "explanation": "Synthetic orange-yellow azo dye used in drinks, desserts, and chips.",
        "health_concerns": "Linked in some studies to hyperactivity in sensitive children; restricted or labeled with warnings in the EU.",
    },
    "e129": {
        "display_name": "Allura Red AC (E129 / INS 129)",
        "category": "colour",
        "explanation": "Synthetic bright red food coloring used in sodas, cereals, and confectionery.",
        "health_concerns": "Associated with EU warning labels regarding attention and activity in children.",
    },
    "e150d": {
        "display_name": "Sulfite Ammonia Caramel (E150d / INS 150d)",
        "category": "colour",
        "explanation": "Dark brown caramel coloring widely used in cola beverages and sauces.",
        "health_concerns": "Contains trace sulfites and processing byproduct 4-MEI, regulated to safe limits.",
    },
    "e415": {
        "display_name": "Xanthan Gum (E415 / INS 415)",
        "category": "thickener / stabilizer",
        "explanation": "Fermentation-derived soluble fibre that thickens sauces, dressings, and gluten-free batters.",
        "health_concerns": "Safe for most people; very large amounts can cause mild bloating.",
    },
    "e412": {
        "display_name": "Guar Gum (E412 / INS 412)",
        "category": "thickener / stabilizer",
        "explanation": "Natural plant-based gum from guar beans used to bind water and improve creaminess.",
        "health_concerns": "Generally safe soluble fibre.",
    },
    "e471": {
        "display_name": "Mono- and Diglycerides of Fatty Acids (E471 / INS 471)",
        "category": "emulsifier",
        "explanation": "Emulsifier made from plant or animal fats that keeps bread soft and ice cream smooth.",
        "health_concerns": "Generally recognized as safe; may be plant- or animal-derived depending on manufacturer.",
    },
    "e500": {
        "display_name": "Sodium Carbonates / Baking Soda (E500 / INS 500)",
        "category": "raising agent",
        "explanation": "Leavening and acidity-regulating agent used in biscuits, cakes, and crackers.",
        "health_concerns": "Safe; contributes slightly to sodium content.",
    },
    "e319": {
        "display_name": "TBHQ (E319 / INS 319)",
        "category": "antioxidant",
        "explanation": "Synthetic antioxidant added to oils and fried snacks to prevent rancidity.",
        "health_concerns": "Regulated to very low concentrations; excess intake in animal studies raised toxicity concerns.",
    },
    "e320": {
        "display_name": "BHA (E320 / INS 320)",
        "category": "antioxidant",
        "explanation": "Synthetic antioxidant preservative used in fats, cereals, and packaged snacks.",
        "health_concerns": "Classified as a possible carcinogen in high-dose animal studies; restricted in some regions.",
    },
    "e321": {
        "display_name": "BHT (E321 / INS 321)",
        "category": "antioxidant",
        "explanation": "Synthetic preservative used to keep fats and oils from oxidizing.",
        "health_concerns": "Debated safety profile at high exposures; many brands are phasing it out.",
    },
    "e250": {
        "display_name": "Sodium Nitrite (E250 / INS 250)",
        "category": "preservative",
        "explanation": "Curing agent used in processed meats to preserve pink color and prevent botulism.",
        "health_concerns": "Can form nitrosamines under high heat; frequent processed meat intake is linked to higher colorectal risk.",
    },
    "cocoa": {
        "display_name": "Cocoa Solids / Cocoa Powder",
        "category": "flavouring / base",
        "explanation": "Roasted, ground cacao bean solids providing chocolate flavor and natural polyphenols.",
        "health_concerns": "Safe; contains small amounts of natural caffeine and theobromine.",
    },
    "milk solids": {
        "display_name": "Milk Solids",
        "category": "dairy / allergen",
        "explanation": "Dehydrated milk proteins, lactose, and minerals used for creaminess and nutrition.",
        "health_concerns": "Major allergen (milk) and source of lactose for lactose-intolerant individuals.",
    },
    "whey": {
        "display_name": "Whey / Whey Protein",
        "category": "dairy / protein",
        "explanation": "Fast-digesting dairy protein separated during cheesemaking.",
        "health_concerns": "Contains milk allergens and sometimes lactose.",
    },
    "oats": {
        "display_name": "Whole Grain Oats",
        "category": "whole grain",
        "explanation": "Cereal grain rich in beta-glucan soluble dietary fibre.",
        "health_concerns": "Naturally nutritious; may contain trace gluten unless certified gluten-free.",
    },
    "water": {
        "display_name": "Water",
        "category": "base",
        "explanation": "Purified water used as a solvent, hydration medium, or beverage base.",
        "health_concerns": "None.",
    },
    "almonds": {
        "display_name": "Almonds",
        "category": "tree nut / whole food",
        "explanation": "Nutrient-dense tree nuts rich in vitamin E, healthy monounsaturated fats, and protein.",
        "health_concerns": "Major tree nut allergen; unsafe for individuals with nut allergies.",
    },
    "peanuts": {
        "display_name": "Peanuts",
        "category": "legume / allergen",
        "explanation": "Protein- and fat-rich legumes widely used in snacks, bars, and spreads.",
        "health_concerns": "Major food allergen capable of causing severe anaphylactic reactions.",
    },
    "butter": {
        "display_name": "Butter",
        "category": "dairy fat",
        "explanation": "Dairy fat churned from milk cream, used for richness and flaky pastry texture.",
        "health_concerns": "Contains milk allergen and high saturated fat.",
    },
    # --- Expanded E-numbers / INS codes & common packaged-food ingredients ---
    "e100": {"display_name": "Curcumin / Turmeric Extract (E100)", "category": "colour", "explanation": "Natural yellow pigment extracted from turmeric root.", "health_concerns": "Generally safe natural color."},
    "e101": {"display_name": "Riboflavin / Vitamin B2 (E101)", "category": "colour / vitamin", "explanation": "Natural yellow color that also functions as vitamin B2.", "health_concerns": "Safe and nutritionally beneficial."},
    "e120": {"display_name": "Carmine / Cochineal (E120 / INS 120)", "category": "colour", "explanation": "Natural crimson red dye derived from crushed cochineal insects.", "health_concerns": "Not vegetarian or vegan; rare allergic reactions reported."},
    "e122": {"display_name": "Carmoisine / Azorubine (E122 / INS 122)", "category": "colour", "explanation": "Synthetic red azo dye used in sweets, syrups, and soft drinks.", "health_concerns": "Carries EU warning for attention/activity in children."},
    "e124": {"display_name": "Ponceau 4R (E124 / INS 124)", "category": "colour", "explanation": "Synthetic red food dye used in desserts, beverages, and snacks.", "health_concerns": "Restricted in the US; carries EU hyperactivity warning."},
    "e127": {"display_name": "Erythrosine / Red 3 (E127 / INS 127)", "category": "colour", "explanation": "Synthetic cherry-pink dye used in candies and cherries.", "health_concerns": "Restricted in several jurisdictions over thyroid concerns in animal studies."},
    "e132": {"display_name": "Indigo Carmine (E132 / INS 132)", "category": "colour", "explanation": "Synthetic blue food dye used in confectionery and drinks.", "health_concerns": "Avoid excessive intake; rare sensitivity reported."},
    "e133": {"display_name": "Brilliant Blue FCF (E133 / INS 133)", "category": "colour", "explanation": "Synthetic blue food coloring used in drinks, icings, and snacks.", "health_concerns": "Approved within limits; some prefer avoiding synthetic dyes for kids."},
    "e140": {"display_name": "Chlorophylls (E140)", "category": "colour", "explanation": "Natural green pigment obtained from plants.", "health_concerns": "Safe."},
    "e150a": {"display_name": "Plain Caramel Colour (E150a)", "category": "colour", "explanation": "Brown color made by heating sugars without ammonia or sulfites.", "health_concerns": "Generally considered the mildest caramel coloring."},
    "e150c": {"display_name": "Ammonia Caramel (E150c)", "category": "colour", "explanation": "Caramel coloring made with ammonia compounds for sauces and baked goods.", "health_concerns": "Contains trace 4-MEI; regulated within daily limits."},
    "e160a": {"display_name": "Beta-Carotene (E160a)", "category": "colour / antioxidant", "explanation": "Natural orange-yellow plant pigment converted to vitamin A.", "health_concerns": "Safe in food quantities."},
    "e160b": {"display_name": "Annatto (E160b)", "category": "colour", "explanation": "Natural orange-yellow food color extracted from achiote seeds.", "health_concerns": "Generally safe; rare sensitivity reported."},
    "e162": {"display_name": "Beetroot Red (E162)", "category": "colour", "explanation": "Natural red pigment extracted from red beets.", "health_concerns": "Safe."},
    "e171": {"display_name": "Titanium Dioxide (E171)", "category": "colour", "explanation": "White mineral pigment used to brighten icings and coated candies.", "health_concerns": "Banned in the EU as a food additive due to genotoxicity concerns."},
    "e200": {"display_name": "Sorbic Acid (E200)", "category": "preservative", "explanation": "Mild antimicrobial preservative inhibiting yeast and mold growth.", "health_concerns": "Low toxicity and widely considered safe."},
    "e210": {"display_name": "Benzoic Acid (E210)", "category": "preservative", "explanation": "Synthetic preservative used in acidic sauces, pickles, and drinks.", "health_concerns": "Avoid combining with vitamin C under heat/light (benzene risk); mild sensitivity possible."},
    "e212": {"display_name": "Potassium Benzoate (E212)", "category": "preservative", "explanation": "Potassium salt of benzoic acid used in soft drinks and condiments.", "health_concerns": "Similar cautions to sodium benzoate."},
    "e220": {"display_name": "Sulphur Dioxide (E220)", "category": "preservative", "explanation": "Preservative and antioxidant used in dried fruits, juices, and wines.", "health_concerns": "Sulphite allergen; may trigger asthma or sensitivity."},
    "e223": {"display_name": "Sodium Metabisulphite (E223 / INS 223)", "category": "preservative", "explanation": "Preservative and dough conditioner used in biscuits, dried fruits, and sauces.", "health_concerns": "Sulphite allergen; avoid if sulphite-sensitive or asthmatic."},
    "e224": {"display_name": "Potassium Metabisulphite (E224 / INS 224)", "category": "preservative", "explanation": "Antimicrobial and antioxidant preservative in beverages and dried fruits.", "health_concerns": "Sulphite allergen."},
    "e260": {"display_name": "Acetic Acid / Vinegar (E260)", "category": "acidity regulator", "explanation": "Primary acid in vinegar, used for tartness and preservation.", "health_concerns": "Safe in food quantities; acidic on tooth enamel and reflux."},
    "e262": {"display_name": "Sodium Diacetate / Acetate (E262)", "category": "preservative", "explanation": "Salt of acetic acid used for tangy flavor and mold control in breads and chips.", "health_concerns": "Safe; contributes small amounts of sodium."},
    "e270": {"display_name": "Lactic Acid (E270)", "category": "acidity regulator", "explanation": "Organic acid naturally produced during fermentation for mild tartness.", "health_concerns": "Safe."},
    "e282": {"display_name": "Calcium Propionate (E282 / INS 282)", "category": "preservative", "explanation": "Mold inhibitor widely used in commercial sliced bread and buns.", "health_concerns": "Generally safe; a small subset report mild headaches or gut irritation."},
    "e296": {"display_name": "Malic Acid (E296)", "category": "acidity regulator", "explanation": "Tart organic acid found naturally in apples and used in sour candies and drinks.", "health_concerns": "Safe; acidic on tooth enamel in heavy intake."},
    "e297": {"display_name": "Fumaric Acid (E297)", "category": "acidity regulator", "explanation": "Organic acid used to add sharp tartness in drink mixes and baked snacks.", "health_concerns": "Safe."},
    "e301": {"display_name": "Sodium Ascorbate (E301)", "category": "antioxidant", "explanation": "Buffered sodium salt of vitamin C used to stop oxidation.", "health_concerns": "Safe; minor sodium contribution."},
    "e306": {"display_name": "Tocopherols / Vitamin E (E306)", "category": "antioxidant", "explanation": "Natural vitamin E extract keeping oils and snacks fresh.", "health_concerns": "Safe."},
    "e307": {"display_name": "Alpha-Tocopherol (E307)", "category": "antioxidant", "explanation": "Vitamin E antioxidant protecting edible fats from going rancid.", "health_concerns": "Safe."},
    "e327": {"display_name": "Calcium Lactate (E327)", "category": "stabilizer", "explanation": "Salt of lactic acid used for firmness and mild calcium fortification.", "health_concerns": "Safe."},
    "e331": {"display_name": "Sodium Citrates (E331 / INS 331)", "category": "acidity regulator", "explanation": "Buffering salt of citric acid used in sodas, processed cheese, and instant foods.", "health_concerns": "Safe; minor sodium source."},
    "e332": {"display_name": "Potassium Citrates (E332)", "category": "acidity regulator", "explanation": "Acidity regulator and stabilizer used in beverages and confectionery.", "health_concerns": "Safe for most; kidney-care patients should monitor potassium."},
    "e334": {"display_name": "Tartaric Acid (E334)", "category": "acidity regulator", "explanation": "Naturally occurring acid from grapes giving sharp tangy flavor.", "health_concerns": "Safe."},
    "e338": {"display_name": "Phosphoric Acid (E338 / INS 338)", "category": "acidity regulator", "explanation": "Acidulant giving cola drinks their sharp bite.", "health_concerns": "Frequent high intake is linked to dental erosion and excess phosphorus load (important in kidney care)."},
    "e339": {"display_name": "Sodium Phosphates (E339)", "category": "emulsifier / stabilizer", "explanation": "Inorganic phosphate salt used in processed cheese, noodles, and meats.", "health_concerns": "High inorganic phosphate intake is best minimized, especially in kidney care."},
    "e341": {"display_name": "Calcium Phosphates (E341)", "category": "anti-caking / raising agent", "explanation": "Mineral salt used in baking powders and powdered mixes.", "health_concerns": "Safe for most; kidney-care caution on added phosphates."},
    "e401": {"display_name": "Sodium Alginate (E401)", "category": "thickener", "explanation": "Seaweed-derived natural gelling agent used in sauces and desserts.", "health_concerns": "Safe soluble fibre."},
    "e406": {"display_name": "Agar-Agar (E406)", "category": "thickener", "explanation": "Plant-based seaweed jelly substitute for gelatin.", "health_concerns": "Safe and vegan-friendly."},
    "e407": {"display_name": "Carrageenan (E407 / INS 407)", "category": "thickener / stabilizer", "explanation": "Red seaweed extract used to thicken flavored milk, sauces, and desserts.", "health_concerns": "Some sensitive IBS/gut individuals report bloating or discomfort."},
    "e410": {"display_name": "Locust Bean Gum (E410)", "category": "thickener", "explanation": "Natural gum from carob seeds used in ice cream and spreads.", "health_concerns": "Generally safe."},
    "e414": {"display_name": "Gum Arabic / Acacia Gum (E414)", "category": "stabilizer", "explanation": "Natural tree sap soluble fibre keeping beverage flavors emulsified.", "health_concerns": "Safe."},
    "e418": {"display_name": "Gellan Gum (E418)", "category": "thickener / stabilizer", "explanation": "Fermentation-derived gum keeping particles suspended in plant milks and drinks.", "health_concerns": "Safe."},
    "e420": {"display_name": "Sorbitol (E420)", "category": "sweetener / humectant", "explanation": "Sugar alcohol providing sweetness and moisture in sugar-free snacks.", "health_concerns": "High FODMAP; excess intake can cause gas or laxative effects (IBS caution)."},
    "e421": {"display_name": "Mannitol (E421)", "category": "sweetener", "explanation": "Low-calorie sugar alcohol used in chewing gums and sugar-free confectionery.", "health_concerns": "High FODMAP; excess may cause bloating or diarrhea."},
    "e422": {"display_name": "Glycerol / Glycerin (E422)", "category": "humectant", "explanation": "Keeps protein bars, cakes, and icings soft and moist.", "health_concerns": "Generally safe; very large amounts can cause mild stomach upset."},
    "e440": {"display_name": "Pectin (E440)", "category": "thickener / gelling agent", "explanation": "Natural fruit fibre used to set jams, jellies, and yogurts.", "health_concerns": "Safe soluble fibre."},
    "e450": {"display_name": "Diphosphates (E450 / INS 450)", "category": "raising agent / stabilizer", "explanation": "Phosphate salt used in baking powders, instant noodles, and processed meats.", "health_concerns": "Monitor added phosphates in kidney care."},
    "e451": {"display_name": "Triphosphates (E451)", "category": "stabilizer", "explanation": "Phosphate additive retaining moisture in noodles and processed meats.", "health_concerns": "Best minimized in kidney care and heart-health diets."},
    "e452": {"display_name": "Polyphosphates (E452)", "category": "emulsifier / stabilizer", "explanation": "Phosphate stabilizer used in instant noodles, dairy, and meats.", "health_concerns": "Monitor added inorganic phosphates in kidney care."},
    "e460": {"display_name": "Cellulose / MCC (E460)", "category": "anti-caking / fibre", "explanation": "Insoluble plant fibre preventing clumping in shredded cheese and low-cal foods.", "health_concerns": "Safe."},
    "e466": {"display_name": "Carboxymethyl Cellulose / CMC (E466 / INS 466)", "category": "thickener / stabilizer", "explanation": "Modified cellulose gum thickening sauces, ice cream, and bakery items.", "health_concerns": "Emerging research suggests heavy intake may affect sensitive gut linings (IBS)."},
    "e472e": {"display_name": "DATEM (E472e / INS 472e)", "category": "emulsifier", "explanation": "Dough strengthener giving commercial bread volume and shelf stability.", "health_concerns": "Generally recognized as safe; check source if strictly vegan."},
    "e476": {"display_name": "Polyglycerol Polyricinoleate / PGPR (E476)", "category": "emulsifier", "explanation": "Castor-bean derived emulsifier reducing cocoa butter needed in chocolates.", "health_concerns": "Safe within daily limits; common marker of ultra-processed chocolate."},
    "e503": {"display_name": "Ammonium Carbonates (E503 / INS 503)", "category": "raising agent", "explanation": "Leavening agent creating crisp texture in biscuits and crackers.", "health_concerns": "Safe."},
    "e551": {"display_name": "Silicon Dioxide (E551 / INS 551)", "category": "anti-caking agent", "explanation": "Prevents spice mixes, coffee, and powdered drinks from clumping.", "health_concerns": "Generally safe in trace amounts."},
    "e627": {"display_name": "Disodium Guanylate (E627 / INS 627)", "category": "flavour enhancer", "explanation": "Savory umami enhancer often paired with MSG in chips and instant noodles.", "health_concerns": "Purine-rich additive; people with Gout / High Uric Acid should limit."},
    "e631": {"display_name": "Disodium Inosinate (E631 / INS 631)", "category": "flavour enhancer", "explanation": "Umami flavor booster commonly paired with MSG in savory snacks.", "health_concerns": "Purine-rich (limit in Gout / High Uric Acid); sometimes meat/fish-derived."},
    "e635": {"display_name": "Disodium 5'-Ribonucleotides (E635 / INS 635)", "category": "flavour enhancer", "explanation": "Blend of E627 and E631 amplifying savory taste in noodles and chips.", "health_concerns": "Avoid excessive intake in Gout / High Uric Acid or MSG sensitivity."},
    "e903": {"display_name": "Carnauba Wax (E903)", "category": "glazing agent", "explanation": "Plant wax coating candies and fruits for shine and shelf stability.", "health_concerns": "Safe and plant-based."},
    "e952": {"display_name": "Cyclamate (E952)", "category": "sweetener", "explanation": "Artificial low-calorie sweetener used in diet beverages in some regions.", "health_concerns": "Banned in the US; regulated in the EU and India."},
    "e954": {"display_name": "Saccharin (E954)", "category": "sweetener", "explanation": "One of the oldest zero-calorie artificial sweeteners.", "health_concerns": "Approved within limits; bitter aftertaste for some."},
    "e960": {"display_name": "Steviol Glycosides / Stevia (E960 / INS 960)", "category": "sweetener", "explanation": "Plant-derived zero-calorie sweetener extracted from stevia leaves.", "health_concerns": "Generally well tolerated; minimal blood glucose impact."},
    "e965": {"display_name": "Maltitol (E965)", "category": "sweetener", "explanation": "Sugar alcohol used in sugar-free chocolates and protein bars.", "health_concerns": "Still raises blood sugar (GI ~35–52) and can cause gas/bloating (IBS/Diabetes note)."},
    "e967": {"display_name": "Xylitol (E967)", "category": "sweetener", "explanation": "Sugar alcohol common in mints and chewing gums supporting dental health.", "health_concerns": "Excess causes GI upset; toxic to dogs."},
    "e968": {"display_name": "Erythritol (E968)", "category": "sweetener", "explanation": "Zero-calorie sugar alcohol used in keto and low-sugar foods.", "health_concerns": "Minimal glycemic impact; recent observational studies raised heart-health questions about heavy intake."},
    "dextrose": {"display_name": "Dextrose (Glucose)", "category": "sweetener", "explanation": "Simple sugar chemically identical to blood glucose.", "health_concerns": "Very high glycemic index (~100); causes rapid blood sugar spikes."},
    "invert syrup": {"display_name": "Invert Sugar Syrup", "category": "sweetener", "explanation": "Liquid blend of glucose and fructose keeping biscuits and sweets moist.", "health_concerns": "Added sugar; spikes blood glucose and adds empty calories."},
    "liquid glucose": {"display_name": "Liquid Glucose", "category": "sweetener", "explanation": "Thick syrup of glucose molecules used in confectionery and snacks.", "health_concerns": "High glycemic index; avoid/limit for diabetes and PCOD."},
    "jaggery": {"display_name": "Jaggery (Gur)", "category": "sweetener", "explanation": "Unrefined cane or palm sugar containing trace minerals.", "health_concerns": "Still primarily sucrose and spikes blood sugar almost like white sugar."},
    "honey": {"display_name": "Honey", "category": "sweetener", "explanation": "Natural sweet liquid produced by bees from flower nectar.", "health_concerns": "Counts as added/free sugar; unsafe for infants under 1 year; not vegan."},
    "corn syrup": {"display_name": "Corn Syrup", "category": "sweetener", "explanation": "Starch-derived glucose syrup used for sweetness and gloss.", "health_concerns": "Added sugar with high glycemic impact."},
    "sunflower oil": {"display_name": "Sunflower Oil", "category": "fat / oil", "explanation": "Common vegetable cooking oil used in snacks and dressings.", "health_concerns": "Lower in saturated fat than palm oil; high in omega-6 fatty acids."},
    "rice bran oil": {"display_name": "Rice Bran Oil", "category": "fat / oil", "explanation": "Mild high-smoke-point cooking oil widely used in Indian snacks.", "health_concerns": "Generally balanced fat profile; still calorie-dense."},
    "canola oil": {"display_name": "Canola / Rapeseed Oil", "category": "fat / oil", "explanation": "Low saturated-fat vegetable oil containing some omega-3 ALA.", "health_concerns": "Generally heart-friendlier than palm oil."},
    "olive oil": {"display_name": "Olive Oil", "category": "fat / oil", "explanation": "Oil pressed from olives rich in monounsaturated fats.", "health_concerns": "Heart-friendly fat in moderate portions."},
    "coconut oil": {"display_name": "Coconut Oil", "category": "fat / oil", "explanation": "Tropical oil rich in saturated fats (~80–90%).", "health_concerns": "High in saturated fat; moderate if managing LDL cholesterol."},
    "hydrogenated vegetable oil": {"display_name": "Hydrogenated Vegetable Oil", "category": "trans fat", "explanation": "Chemically hardened fat used for crispiness and long shelf life.", "health_concerns": "May contain artificial trans fats harmful to heart health."},
    "vanaspati": {"display_name": "Vanaspati (Hydrogenated Fat)", "category": "trans fat", "explanation": "Hydrogenated vegetable fat used in Indian sweets and baked goods.", "health_concerns": "High saturated/trans fat risk; poor choice for heart and liver health."},
    "ghee": {"display_name": "Ghee (Clarified Butter)", "category": "dairy fat", "explanation": "Clarified butterfat widely used in Indian cooking and sweets.", "health_concerns": "High in saturated fat; contains trace milk proteins (not vegan)."},
    "refined wheat flour": {"display_name": "Refined Wheat Flour (Maida)", "category": "grain / base", "explanation": "Highly refined wheat flour stripped of bran and germ.", "health_concerns": "Low fibre, contains gluten, and spikes blood sugar rapidly."},
    "whole wheat flour": {"display_name": "Whole Wheat Flour (Atta)", "category": "whole grain", "explanation": "Whole-grain wheat flour retaining fibre-rich bran and germ.", "health_concerns": "Contains gluten; healthier carb base than refined maida."},
    "gram flour": {"display_name": "Gram Flour (Besan / Chickpea Flour)", "category": "legume / grain", "explanation": "Protein- and fibre-rich flour ground from chickpeas.", "health_concerns": "Naturally gluten-free and lower GI than refined wheat flour."},
    "rice flour": {"display_name": "Rice Flour / Rice Meal", "category": "grain / base", "explanation": "Ground white or brown rice used in extruded snacks and gluten-free goods.", "health_concerns": "Gluten-free, though white rice flour has a fairly high glycemic index."},
    "corn meal": {"display_name": "Corn Meal / Maize Flour", "category": "grain / base", "explanation": "Milled dried corn used as the base of puffed snacks and nachos.", "health_concerns": "Naturally gluten-free; extruded snacks are often calorie-dense."},
    "ragi": {"display_name": "Finger Millet (Ragi)", "category": "whole grain", "explanation": "Traditional whole grain rich in calcium and dietary fibre.", "health_concerns": "Nutritious, gluten-free choice."},
    "bajra": {"display_name": "Pearl Millet (Bajra)", "category": "whole grain", "explanation": "Whole millet rich in iron, fibre, and complex carbs.", "health_concerns": "Gluten-free and supportive for steady blood sugar."},
    "jowar": {"display_name": "Sorghum (Jowar)", "category": "whole grain", "explanation": "Ancient whole grain naturally free of gluten with antioxidants.", "health_concerns": "Nutritious whole-grain option."},
    "soy protein isolate": {"display_name": "Soy Protein Isolate", "category": "protein", "explanation": "Concentrated plant protein extracted from defatted soybeans.", "health_concerns": "Soy allergen; note thyroid medication timing if hypothyroid."},
    "pea protein": {"display_name": "Pea Protein", "category": "protein", "explanation": "Hypoallergenic plant protein extracted from yellow split peas.", "health_concerns": "Dairy-free, gluten-free, and generally well tolerated."},
    "whey protein isolate": {"display_name": "Whey Protein Isolate", "category": "dairy / protein", "explanation": "Highly filtered dairy protein very low in fat and lactose.", "health_concerns": "Contains milk allergen (unsafe for milk allergy; usually low lactose)."},
    "caffeine": {"display_name": "Caffeine", "category": "stimulant", "explanation": "Natural stimulant in coffee, tea, cola, and energy drinks.", "health_concerns": "Limit in pregnancy, hypertension, acid reflux, anxiety, and for children."},
    "taurine": {"display_name": "Taurine", "category": "amino acid", "explanation": "Amino sulfonic acid commonly added to energy drinks.", "health_concerns": "Best avoided in energy drinks for children and pregnancy."},
    "casein": {"display_name": "Casein / Caseinates", "category": "dairy / protein", "explanation": "Slow-digesting milk protein used as an emulsifier or protein boost.", "health_concerns": "Major milk allergen."},
    "lactose": {"display_name": "Lactose", "category": "dairy / sweetener", "explanation": "Naturally occurring milk sugar used in baked goods and snacks.", "health_concerns": "Triggers symptoms in lactose intolerance and milk allergy."},
    "skim milk powder": {"display_name": "Skim Milk Powder", "category": "dairy / allergen", "explanation": "Dried non-fat milk adding creaminess and protein.", "health_concerns": "Milk allergen and lactose source."},
    "gelatin": {"display_name": "Gelatin / Gelatine", "category": "gelling agent", "explanation": "Protein gelling agent usually extracted from animal collagen (bovine or porcine).", "health_concerns": "Not vegetarian, vegan, or Jain; check Halal certification."},
    "yeast extract": {"display_name": "Yeast Extract", "category": "flavour enhancer", "explanation": "Concentrated yeast rich in natural glutamates for savory flavor.", "health_concerns": "High in natural glutamates and purines (limit in gout/uric acid or MSG sensitivity)."},
    "garlic powder": {"display_name": "Garlic Powder", "category": "seasoning", "explanation": "Dehydrated ground garlic adding savory aroma.", "health_concerns": "Avoided in Jain diets; high FODMAP (may trigger IBS or acid reflux)."},
    "onion powder": {"display_name": "Onion Powder", "category": "seasoning", "explanation": "Dehydrated ground onion used in savory seasonings.", "health_concerns": "Avoided in Jain diets; high FODMAP (may trigger IBS or acid reflux)."},
    "red chilli": {"display_name": "Red Chilli / Chili Powder", "category": "spice", "explanation": "Ground dried chili peppers giving heat and color.", "health_concerns": "May aggravate acid reflux / GERD, gastritis, or ulcers."},
    "black salt": {"display_name": "Black Salt (Kala Namak)", "category": "seasoning", "explanation": "Sulfurous mineral salt used in Indian snacks and chutneys.", "health_concerns": "High in sodium; watch for hypertension and kidney care."},
    "iodised salt": {"display_name": "Iodised Salt", "category": "seasoning", "explanation": "Table salt fortified with iodine to prevent deficiency.", "health_concerns": "High sodium raises blood pressure; monitor in hypertension/kidney care."},
    "tapioca starch": {"display_name": "Tapioca Starch", "category": "thickener / filler", "explanation": "Starch extracted from cassava root for crispiness and thickening.", "health_concerns": "Gluten-free, low fibre, fairly high glycemic index."},
    "modified corn starch": {"display_name": "Modified Corn Starch", "category": "thickener / stabilizer", "explanation": "Processed starch maintaining thickness through freezing or heating.", "health_concerns": "High glycemic filler; common marker of ultra-processed foods."},
    "potato starch": {"display_name": "Potato Starch", "category": "thickener / filler", "explanation": "Refined starch from potatoes used as binder and thickener.", "health_concerns": "Gluten-free; high glycemic impact."},
    "inulin": {"display_name": "Inulin / Chicory Root Fibre", "category": "prebiotic fibre", "explanation": "Soluble prebiotic fibre added to bars and low-sugar foods.", "health_concerns": "Supports gut bacteria; high FODMAP (may cause gas/bloating in IBS)."},
    "psyllium": {"display_name": "Psyllium Husk (Isabgol)", "category": "fibre", "explanation": "Gentle soluble fibre supporting digestion and cholesterol.", "health_concerns": "Generally safe; drink plenty of water."},
    "chia seeds": {"display_name": "Chia Seeds", "category": "whole food", "explanation": "Nutrient-dense seeds rich in omega-3 ALA, fibre, and protein.", "health_concerns": "Generally safe and beneficial."},
    "flax seeds": {"display_name": "Flax Seeds (Alsi)", "category": "whole food", "explanation": "Whole seeds high in fibre, lignans, and plant omega-3s.", "health_concerns": "Supportive for heart and hormone health."},
    "peanut butter": {"display_name": "Peanut Butter", "category": "spread / allergen", "explanation": "Ground roasted peanuts providing protein and healthy fats.", "health_concerns": "Severe peanut allergen; check labels for added sugar or palm oil."},
    "sesame": {"display_name": "Sesame Seeds (Til)", "category": "seed / allergen", "explanation": "Oil-rich seeds high in calcium and healthy fats.", "health_concerns": "Major allergen (sesame)."},
    "mustard": {"display_name": "Mustard Seeds / Oil", "category": "spice / allergen", "explanation": "Pungent condiment seed and culinary oil.", "health_concerns": "Recognized allergen (mustard)."},
    "walnuts": {"display_name": "Walnuts", "category": "tree nut / whole food", "explanation": "Brain- and heart-supportive tree nut rich in omega-3 ALA.", "health_concerns": "Major tree nut allergen."},
    "cashews": {"display_name": "Cashews", "category": "tree nut / whole food", "explanation": "Creamy tree nuts rich in magnesium and copper.", "health_concerns": "Major tree nut allergen."},
    "hazelnuts": {"display_name": "Hazelnuts", "category": "tree nut / whole food", "explanation": "Sweet tree nuts commonly used in chocolate spreads and snacks.", "health_concerns": "Major tree nut allergen."},
    "sunflower lecithin": {"display_name": "Sunflower Lecithin (E322)", "category": "emulsifier", "explanation": "Soy-free natural emulsifier extracted from sunflower seeds.", "health_concerns": "Generally safe and allergen-friendly."},
    "artificial flavour": {"display_name": "Artificial Flavouring", "category": "flavouring", "explanation": "Lab-synthesized flavor compounds mimicking natural taste.", "health_concerns": "Generally regulated as safe; indicates ultra-processed formulation."},
    "natural flavour": {"display_name": "Natural Flavouring", "category": "flavouring", "explanation": "Flavor extracts derived from plant or animal sources.", "health_concerns": "Usually safe; exact source may not be disclosed (vegan/allergen check)."},
    "baking powder": {"display_name": "Baking Powder", "category": "raising agent", "explanation": "Blend of baking soda and mild acids causing dough to rise.", "health_concerns": "Safe; contributes modest sodium."},
    "yeast": {"display_name": "Baker's Yeast", "category": "fermentation agent", "explanation": "Microorganism leavening bread and adding savory aroma.", "health_concerns": "Avoided in strict Jain diets; safe for most others."},
    "puffed rice": {"display_name": "Puffed Rice (Murmura)", "category": "grain / base", "explanation": "Light expanded rice used in snacks and bars.", "health_concerns": "Low fat and gluten-free, though high glycemic index."},
    "soybean oil": {"display_name": "Soybean Oil", "category": "fat / oil", "explanation": "Neutral vegetable oil commonly used in snacks and mayo.", "health_concerns": "Refined soybean oil usually removes most soy protein, but verify if severely allergic."},
    "corn oil": {"display_name": "Corn Oil", "category": "fat / oil", "explanation": "Refined cooking oil pressed from corn germ.", "health_concerns": "Calorie-dense; high in omega-6 fats."},
    "palm kernel oil": {"display_name": "Palm Kernel Oil", "category": "fat / oil", "explanation": "Oil from the palm seed (~80% saturated fat) used in confectionery coatings.", "health_concerns": "Very high saturated fat; poorer choice for cholesterol and heart health."},
    "palmitic acid": {"display_name": "Palm-Derived Fatty Acid", "category": "fat / oil", "explanation": "Saturated fatty acid derived largely from palm oil.", "health_concerns": "High intake raises LDL cholesterol."},
    "calcium carbonate": {"display_name": "Calcium Carbonate (E170)", "category": "mineral / stabilizer", "explanation": "Calcium mineral salt used for fortification and acidity control.", "health_concerns": "Safe in normal amounts."},
    "iron": {"display_name": "Iron (Fortification)", "category": "mineral / vitamin", "explanation": "Essential mineral supporting red blood cell oxygen transport.", "health_concerns": "Beneficial for anemia/iron deficiency."},
    "vitamin d": {"display_name": "Vitamin D", "category": "vitamin", "explanation": "Fat-soluble vitamin supporting bone density and immune function.", "health_concerns": "Beneficial."},
    "folic acid": {"display_name": "Folic Acid (Vitamin B9)", "category": "vitamin", "explanation": "Essential B vitamin fortified in grains and cereals.", "health_concerns": "Important nutrient especially during pregnancy."},
    "monk fruit": {"display_name": "Monk Fruit Extract", "category": "sweetener", "explanation": "Natural zero-calorie sweetener extracted from luo han guo fruit.", "health_concerns": "Well tolerated with no glycemic spike."},
    "whey powder": {"display_name": "Whey Powder", "category": "dairy / allergen", "explanation": "Dried liquid byproduct from cheesemaking rich in lactose and dairy proteins.", "health_concerns": "Contains milk allergen and lactose."},
}

# Alias map so INS / E-code variants resolve cleanly to the same seed entry
_CODE_PATTERN = re.compile(r"\b(?:e|ins)\s*[-]?\s*(\d{3,4}[a-z]?)\b", re.IGNORECASE)


def normalize_ingredient_name(raw_name: str) -> str:
    """Normalize an ingredient string or E/INS code for consistent cache lookup."""
    cleaned = re.sub(r"\([^)]*\)", " ", raw_name).strip().lower()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # Check if raw text contains an E-number or INS code (e.g. "INS 322" or "E-330")
    code_match = _CODE_PATTERN.search(raw_name)
    if code_match:
        code_key = f"e{code_match.group(1).lower()}"
        if code_key in SEED_KNOWLEDGE:
            return code_key

    return cleaned or raw_name.strip().lower()


_WORD_REGEXES: list[tuple[re.Pattern[str], dict[str, str]]] = [
    (re.compile(rf"\b{re.escape(key)}\b", re.IGNORECASE), entry)
    for key, entry in SEED_KNOWLEDGE.items()
    if len(key) >= 4
]


def lookup_seed_knowledge(raw_name: str) -> dict[str, str] | None:
    """Look up a normalized ingredient or E/INS code in the curated seed dictionary."""
    norm = normalize_ingredient_name(raw_name)
    if norm in SEED_KNOWLEDGE:
        return SEED_KNOWLEDGE[norm]

    lowered = raw_name.lower()
    for rx, entry in _WORD_REGEXES:
        if rx.search(lowered):
            return entry
    return None
