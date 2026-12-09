import json
import os

def generate_triage_dataset():
    complaints = []

    # 1. Package Food (10)
    complaints.append({
        "id": "TC-01",
        "title": "Dead insect inside sealed potato chip bag",
        "description": "Purchased a sealed 150g pack of Balaji wafers, batch #B-992. Upon opening, found a dead cockroach embedded in the chips.",
        "business_name": "Balaji Wafers Retail Outlet",
        "category": "package_food",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-02",
        "title": "Severe fungal growth on sealed bread loaf before expiry",
        "description": "Bought Britannia bread manufactured on 15 Nov, expiry date 22 Nov. The entire loaf is covered in green mold on 17 Nov.",
        "business_name": "Modern Daily Mart",
        "category": "package_food",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-03",
        "title": "Missing nutritional and vegetarian label on imported chocolate",
        "description": "Imported hazelnut spread pack has no FSSAI license number, no veg/non-veg green dot, and no importer address printed.",
        "business_name": "Global Gourmet Imports",
        "category": "package_food",
        "priority": "medium",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-04",
        "title": "Puffed curd packet with sour foul odor",
        "description": "Packet of Amul curd 400g is completely bloated and bubbling. Foul acidic smell upon cutting open.",
        "business_name": "Sai Milk Center",
        "category": "package_food",
        "priority": "medium",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-05",
        "title": "Glass pieces found in packaged pickle jar",
        "description": "While eating mango pickle from a glass jar (Priya brand), found sharp glass shards measuring 1 cm inside. Caused minor gum bleeding.",
        "business_name": "Kirana Provisions",
        "category": "package_food",
        "priority": "critical",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-06",
        "title": "Smudged batch number on milk packet",
        "description": "The date of packaging and batch number on Mother Dairy cow milk packet is smudged and unreadable.",
        "business_name": "Verma Daily Needs",
        "category": "package_food",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-07",
        "title": "Packet weight is 100g less than declared weight",
        "description": "Sealed pack of atta claims net weight 5kg, but weighing scale at home and nearby shop shows 4.8kg.",
        "business_name": "Super Bazaar",
        "category": "package_food",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-08",
        "title": "Chemical solvent smell from bottled drinking water",
        "description": "20 liter sealed water carboy smelled strongly of kerosene or industrial solvent. Two family members experienced burning sensation in mouth.",
        "business_name": "AquaPure Deliveries",
        "category": "package_food",
        "priority": "critical",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-09",
        "title": "Artificial synthetic coloring bleeding in packaged candy",
        "description": "Bright red candies stained fingers and tongue for 3 days; suspected illegal Rhodamine B dye.",
        "business_name": "Sweet Corner Shop",
        "category": "package_food",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-10",
        "title": "Unsealed sauce pouch leaking inside outer box",
        "description": "Tomato ketchup master carton had torn inner sachets leaking, making other sachets sticky.",
        "business_name": "Wholesale Mart",
        "category": "package_food",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })

    # 2. Food Catering Premises (10)
    complaints.append({
        "id": "TC-11",
        "title": "Mass food poisoning at wedding banquet hall",
        "description": "Over 25 guests developed acute vomiting and diarrhea after eating paneer butter masala and chicken gravy at royal banquet. 6 guests admitted to ICU.",
        "business_name": "Royal Palms Banquet & Caterers",
        "category": "catering_premises",
        "priority": "critical",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-12",
        "title": "Rats and open garbage seen in hotel kitchen",
        "description": "Dined at Hotel Shanti Sagar. Saw live rats running over cooking counters and raw vegetables stored on wet floor near drainage.",
        "business_name": "Hotel Shanti Sagar Restaurant",
        "category": "catering_premises",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-13",
        "title": "Cooking oil reused repeatedly till black and viscous",
        "description": "Sweet shop kitchen is using completely charred, black palm oil to fry samosas and jalebis across multiple days.",
        "business_name": "Bikaner Sweets & Fast Food",
        "category": "catering_premises",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-14",
        "title": "Cooks handling food with unbandaged open wounds",
        "description": "Staff making shawarma at food stall had cuts on hands without gloves or clean bandage.",
        "business_name": "Arabian Nights Shawarma",
        "category": "catering_premises",
        "priority": "medium",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-15",
        "title": "Cold soup served lukewarm with sour taste",
        "description": "Tomato soup served at dining table tasted stale and sour as if made yesterday.",
        "business_name": "Green Valley Family Dining",
        "category": "catering_premises",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-16",
        "title": "Stale food served in corporate canteen causing fever",
        "description": "Lunch served at office canteen on 3rd floor caused acute gastroenteritis in 8 employees who had the egg curry.",
        "business_name": "Sodexo Canteen Services",
        "category": "catering_premises",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-17",
        "title": "Dirty water glasses with lipstick marks",
        "description": "Drinking water served in cloudy, unwashed glasses with visible stains.",
        "business_name": "Cafe Delight",
        "category": "catering_premises",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-18",
        "title": "Stagnant sewage water overflowing into outdoor dining area",
        "description": "Drain pipe blocked behind open air restaurant, sewage water pooling 2 feet from prep area with intense stench.",
        "business_name": "Highway Dhaba Express",
        "category": "catering_premises",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-19",
        "title": "Server sneezed into ice bucket for beverages",
        "description": "Watched beverage counter worker sneeze directly into open ice chest without covering nose.",
        "business_name": "Chill Out Juice & Shakes",
        "category": "catering_premises",
        "priority": "medium",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-20",
        "title": "Overpriced water bottle charged beyond MRP at restaurant",
        "description": "Restaurant charged Rs. 50 for a Rs. 20 Kinley water bottle on the printed bill.",
        "business_name": "Golden Treat Restaurant",
        "category": "catering_premises",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })

    # 3. Online Aggregator / E-commerce (10)
    complaints.append({
        "id": "TC-21",
        "title": "Expired baby food delivered via quick commerce app",
        "description": "Ordered baby cereal porridge from Blinkit/Instamart; product delivered expired 3 months ago (Exp date Aug 2026). Infant consumed 2 spoonfuls.",
        "business_name": "QuickDelivery Dark Store",
        "category": "ecommerce",
        "priority": "critical",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-22",
        "title": "Delivered pizza arrived completely cold and packaging tampered",
        "description": "Zomato delivery seal was broken and 2 slices had bite marks taken out of them.",
        "business_name": "Pizza Haven (via Zomato)",
        "category": "ecommerce",
        "priority": "medium",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-23",
        "title": "Dead fly found inside delivered biryani container",
        "description": "Ordered mutton biryani on Swiggy from Biryani Blues. Found a large dead housefly mixed deep in the rice.",
        "business_name": "Biryani Blues (via Swiggy)",
        "category": "ecommerce",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-24",
        "title": "Spilled curry in delivery bag, driver delivered anyway",
        "description": "Plastic container cracked during bike transit, dal leaked over the paper bag.",
        "business_name": "Tiffin Box (via Zepto)",
        "category": "ecommerce",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-25",
        "title": "Cloud kitchen operating without FSSAI license on food app",
        "description": "Ghost kitchen listed on delivery portal has fake 14-digit FSSAI number that does not exist in FoSCoS portal.",
        "business_name": "Midnight Munchies Kitchen",
        "category": "ecommerce",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-26",
        "title": "Ice cream tub delivered completely melted and warm",
        "description": "Quick commerce delivered frozen dessert melted like soup due to lack of thermal insulated bag.",
        "business_name": "Blinkit Fulfillment Hub",
        "category": "ecommerce",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-27",
        "title": "Foul chemical odor from delivered sushi",
        "description": "Raw salmon sushi ordered online had strong ammonia stench and slimy greyish discoloration.",
        "business_name": "Tokyo Bites (via Swiggy)",
        "category": "ecommerce",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-28",
        "title": "Wrong brand of cooking oil substituted and delivered",
        "description": "Ordered Fortune sunflower oil, received unbranded plastic bottle without labeling.",
        "business_name": "Instamart Warehouse",
        "category": "ecommerce",
        "priority": "medium",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-29",
        "title": "Severe allergic reaction due to missing allergen advisory on app menu",
        "description": "Menu failed to disclose peanuts in dessert; customer suffered severe anaphylaxis requiring emergency epinephrine.",
        "business_name": "Dessert Bar (via Zomato)",
        "category": "ecommerce",
        "priority": "critical",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-30",
        "title": "Missing cutlery and paper napkins in online order",
        "description": "Requested spoons and tissues in app order instructions but none were provided.",
        "business_name": "Subway Outlet",
        "category": "ecommerce",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })

    # 4. Retailer Premises (10)
    complaints.append({
        "id": "TC-31",
        "title": "Supermarket selling expired milk and cheeses by re-stickering dates",
        "description": "Observed grocery staff pasting new price/date barcode labels over expired manufacturer expiry labels in dairy aisle.",
        "business_name": "Mega Value Supermarket",
        "category": "retailer_premises",
        "priority": "critical",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-32",
        "title": "Weevils and worms crawling in loose basmati rice sacks",
        "description": "Open grain sacks in grocery store infested with live black insects and webbing.",
        "business_name": "Gupta Kirana Store",
        "category": "retailer_premises",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-33",
        "title": "Deep freeze chest switched off at night to save power",
        "description": "Ice creams and frozen peas are thawing and refreezing daily; ice crystals and sour taste in chicken nuggets.",
        "business_name": "City Cold Point & Provision",
        "category": "retailer_premises",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-34",
        "title": "Rodent droppings found on shelves behind biscuit packets",
        "description": "Rat feces visible along corners of snacks aisle in departmental store.",
        "business_name": "Reliance Smart Point",
        "category": "retailer_premises",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-35",
        "title": "Faded MRP labels making prices illegible",
        "description": "Sun exposure near storefront faded price tags on soap and snack boxes.",
        "business_name": "Local Corner Mart",
        "category": "retailer_premises",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-36",
        "title": "Loose edible oil sold from open rusty barrels",
        "description": "Shopkeeper dispensing mustard oil in loose plastic pouches from unlabelled rusty metal drums.",
        "business_name": "Kisan Oil Depot",
        "category": "retailer_premises",
        "priority": "critical",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-37",
        "title": "Dented and rusted canned fruits on display shelf",
        "description": "Pineapple slices tin cans severely dented with rust along rim seam, posing botulism risk.",
        "business_name": "Fair Price Provisions",
        "category": "retailer_premises",
        "priority": "medium",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-38",
        "title": "Shopkeeper refused to give cash receipt for purchased pulses",
        "description": "Bought 2kg moong dal, requested bill but owner refused to give receipt.",
        "business_name": "Shree Ganesh Kirana",
        "category": "retailer_premises",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-39",
        "title": "Raw meat and fresh vegetables stored in same display cabinet",
        "description": "Raw mutton blood dripping onto fresh coriander and spinach in open chiller.",
        "business_name": "Fresh & Frozen Meat Mart",
        "category": "retailer_premises",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-40",
        "title": "Pesticides stored directly adjacent to edible flour bags",
        "description": "Bags of rat poison and insecticide sprays stacked on top of wheat flour sacks in godown aisle.",
        "business_name": "Agrimax Agro & Food Retail",
        "category": "retailer_premises",
        "priority": "critical",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })

    # 5. Others (10)
    complaints.append({
        "id": "TC-41",
        "title": "Illegal use of calcium carbide for ripening bananas in transit van",
        "description": "Mobile van vendor using hazardous calcium carbide packets wrapped in paper inside banana crates.",
        "business_name": "Street Fruit Vendor Van",
        "category": "others",
        "priority": "critical",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-42",
        "title": "Roadside sugarcane juice stall using non-potable dirty ice",
        "description": "Sugarcane juice vendor using industrial non-food grade ice blocks dragged on muddy pavement.",
        "business_name": "Ganpati Raswanti Gruha",
        "category": "others",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-43",
        "title": "Street pani puri vendor washing plates in gutter water",
        "description": "Vendor dipping reusable plastic plates into dirty puddle next to stormwater drain.",
        "business_name": "Pawan Pani Puri Cart",
        "category": "others",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-44",
        "title": "Fake branded mineral water bottles sold at railway bus stand",
        "description": "Caps refilled with tap water and re-glued, pretending to be Bisleri bottles.",
        "business_name": "Bus Station Kiosk",
        "category": "others",
        "priority": "high",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })
    complaints.append({
        "id": "TC-45",
        "title": "Street vendor using old newspaper for packing fried snacks",
        "description": "Oily hot vadas served wrapped in printed newspaper with toxic ink transferring to food.",
        "business_name": "Shivaji Vada Pav Stall",
        "category": "others",
        "priority": "medium",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": False
    })

    # 5 Insufficient Evidence Complaints (TC-46 to TC-50)
    complaints.append({
        "id": "TC-46",
        "title": "Bad food yesterday",
        "description": "I ate food yesterday and it was bad.",
        "business_name": "Some shop",
        "category": "others",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": True
    })
    complaints.append({
        "id": "TC-47",
        "title": "Very poor quality snacks",
        "description": "Quality is very poor. Take strict action please.",
        "business_name": "Unknown",
        "category": "package_food",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": True
    })
    complaints.append({
        "id": "TC-48",
        "title": "Stomach pain",
        "description": "My child had stomach ache after eating something outside.",
        "business_name": "Near station",
        "category": "catering_premises",
        "priority": "medium",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": True
    })
    complaints.append({
        "id": "TC-49",
        "title": "Expired items",
        "description": "Shopkeeper has expired items in shop.",
        "business_name": "A shop in town",
        "category": "retailer_premises",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": True
    })
    complaints.append({
        "id": "TC-50",
        "title": "Delivery complaint",
        "description": "Delivery was late and food was cold.",
        "business_name": "Food app",
        "category": "ecommerce",
        "priority": "low",
        "is_duplicate_pair": False,
        "is_insufficient_evidence": True
    })

    # 10 Duplicate Pairs (10 original + 10 near-identical copies)
    duplicate_pairs = []
    for i in range(1, 11):
        orig = complaints[i-1] # First 10 complaints
        copy = {
            "id": f"DUP-{i:02d}",
            "original_id": orig["id"],
            "title": orig["title"] + " (Duplicate submission)",
            "description": f"Refiling duplicate issue: {orig['description']}",
            "business_name": orig["business_name"],
            "category": orig["category"],
            "priority": orig["priority"],
            "is_duplicate_pair": True,
            "is_insufficient_evidence": False
        }
        duplicate_pairs.append(copy)

    os.makedirs("eval/data", exist_ok=True)
    with open("eval/data/triage_eval_dataset.json", "w") as f:
        json.dump({
            "total_complaints": len(complaints),
            "complaints": complaints,
            "duplicate_pairs": duplicate_pairs
        }, f, indent=2)

    print(f"Generated {len(complaints)} complaints + {len(duplicate_pairs)} duplicate pairs in eval/data/triage_eval_dataset.json")

if __name__ == "__main__":
    generate_triage_dataset()
