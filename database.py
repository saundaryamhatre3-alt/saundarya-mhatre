import sqlite3

DB_NAME = "plants.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Plants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            season TEXT NOT NULL,
            location TEXT NOT NULL CHECK(location IN ('Indoor', 'Outdoor', 'Both')),
            benefits TEXT NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Plant_Stages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plant_id INTEGER NOT NULL,
            stage TEXT NOT NULL CHECK(stage IN ('Seedling', 'Vegetative', 'Flowering & Fruiting')),
            sunlight TEXT NOT NULL,
            watering TEXT NOT NULL,
            fertilizer TEXT NOT NULL,
            FOREIGN KEY (plant_id) REFERENCES Plants(id) ON DELETE CASCADE,
            UNIQUE(plant_id, stage)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS User_Searches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plant_name TEXT NOT NULL,
            season TEXT NOT NULL,
            location TEXT NOT NULL,
            stage TEXT NOT NULL,
            searched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        INSERT OR IGNORE INTO Plants (name, season, location, benefits)
        VALUES (?, ?, ?, ?)
    ''', ("Tomato", "Summer", "Outdoor", "Rich in Vitamin C and antioxidants. Great for heart health and immunity."))

    cursor.execute('''
        INSERT OR IGNORE INTO Plants (name, season, location, benefits)
        VALUES (?, ?, ?, ?)
    ''', ("Tulsi", "All Seasons", "Both", "Medicinal herb. Boosts immunity, relieves stress and cold symptoms."))

    cursor.execute('''
        INSERT OR IGNORE INTO Plants (name, season, location, benefits)
        VALUES (?, ?, ?, ?)
    ''', ("Money Plant", "All Seasons", "Indoor", "Purifies indoor air. Believed to bring good luck and prosperity."))

    tomato = cursor.execute("SELECT id FROM Plants WHERE name='Tomato'").fetchone()
    if tomato:
        stages = [
            (tomato['id'], "Seedling",
             "Bright indirect light, 4-6 hrs/day. Avoid direct harsh sun.",
             "Water gently once a day. Keep soil moist but not waterlogged.",
             "No fertilizer needed. Use only seed-starting mix."),
            (tomato['id'], "Vegetative",
             "Full sun, 6-8 hrs/day.",
             "Water deeply 2-3 times per week.",
             "Nitrogen-rich fertilizer (e.g. 10-5-5) every 2 weeks."),
            (tomato['id'], "Flowering & Fruiting",
             "Full sun, minimum 8 hrs/day for good fruiting.",
             "Consistent watering, 3-4 times per week. Avoid wetting leaves.",
             "Switch to phosphorus & potassium fertilizer (e.g. 5-10-10)."),
        ]
        cursor.executemany('''
            INSERT OR IGNORE INTO Plant_Stages (plant_id, stage, sunlight, watering, fertilizer)
            VALUES (?, ?, ?, ?, ?)
        ''', stages)

    conn.commit()
    conn.close()
    print("Database initialized successfully!")


def get_recommendation(plant_name, season, location, stage):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute('''
        INSERT INTO User_Searches (plant_name, season, location, stage)
        VALUES (?, ?, ?, ?)
    ''', (plant_name, season, location, stage))
    conn.commit()

    cursor.execute('''
        SELECT * FROM Plants
        WHERE LOWER(name) = LOWER(?)
        AND (LOWER(season) = LOWER(?) OR season = 'All Seasons')
        AND (LOWER(location) = LOWER(?) OR location = 'Both')
    ''', (plant_name, season, location))
    plant = cursor.fetchone()

    if not plant:
        cursor.execute('SELECT * FROM Plants WHERE LOWER(name) = LOWER(?)', (plant_name,))
        plant = cursor.fetchone()

    if not plant:
        conn.close()
        return None

    cursor.execute('''
        SELECT * FROM Plant_Stages
        WHERE plant_id = ? AND LOWER(stage) = LOWER(?)
    ''', (plant['id'], stage))
    stage_data = cursor.fetchone()

    conn.close()

    result = dict(plant)
    if stage_data:
        result['stage']      = stage_data['stage']
        result['sunlight']   = stage_data['sunlight']
        result['watering']   = stage_data['watering']
        result['fertilizer'] = stage_data['fertilizer']
    else:
        result['stage']      = stage
        result['sunlight']   = "No stage-specific data added yet. Please update via Admin page."
        result['watering']   = "No stage-specific data added yet. Please update via Admin page."
        result['fertilizer'] = "No stage-specific data added yet. Please update via Admin page."

    return result


def get_all_plants():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT name FROM Plants ORDER BY name')
    plants = [row['name'] for row in cursor.fetchall()]
    conn.close()
    return plants


def get_all_plants_full():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM Plants ORDER BY name')
    plants = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return plants


def get_recent_searches(limit=5):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT plant_name, season, location, stage, searched_at
        FROM User_Searches ORDER BY searched_at DESC LIMIT ?
    ''', (limit,))
    results = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return results


def add_plant(name, season, location, benefits,
              seedling_sun, seedling_water, seedling_fert,
              veg_sun, veg_water, veg_fert,
              flower_sun, flower_water, flower_fert):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO Plants (name, season, location, benefits)
            VALUES (?, ?, ?, ?)
        ''', (name, season, location, benefits))
        plant_id = cursor.lastrowid

        stages = [
            (plant_id, "Seedling",            seedling_sun, seedling_water, seedling_fert),
            (plant_id, "Vegetative",           veg_sun,      veg_water,      veg_fert),
            (plant_id, "Flowering & Fruiting", flower_sun,   flower_water,   flower_fert),
        ]
        cursor.executemany('''
            INSERT INTO Plant_Stages (plant_id, stage, sunlight, watering, fertilizer)
            VALUES (?, ?, ?, ?, ?)
        ''', stages)

        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False


def delete_plant(plant_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT name FROM Plants WHERE id = ?', (plant_id,))
    row = cursor.fetchone()
    if row:
        name = row['name']
        cursor.execute('DELETE FROM Plants WHERE id = ?', (plant_id,))
        conn.commit()
        conn.close()
        return name
    conn.close()
    return None


if __name__ == "__main__":
    init_db()