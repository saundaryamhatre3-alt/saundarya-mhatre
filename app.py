from flask import Flask, render_template, request, redirect, url_for, flash
from database import (init_db, get_recommendation, get_all_plants,
                      get_recent_searches, get_all_plants_full,
                      add_plant, delete_plant)

app = Flask(__name__)
app.secret_key = "plantwisesecret"

init_db()

@app.route('/')
def index():
    plants = get_all_plants()
    recent = get_recent_searches()
    return render_template('index.html', plants=plants, recent=recent)

@app.route('/recommend', methods=['POST'])
def recommend():
    plant_name = request.form.get('plant_name', '').strip()
    season     = request.form.get('season', '').strip()
    location   = request.form.get('location', '').strip()
    stage      = request.form.get('stage', '').strip()

    error  = None
    result = None

    if not all([plant_name, season, location, stage]):
        error = "Please fill in all fields."
    else:
        result = get_recommendation(plant_name, season, location, stage)
        if not result:
            error = f"No data found for '{plant_name}'. Try a different name or check spelling."

    plants = get_all_plants()
    recent = get_recent_searches()
    return render_template('result.html', result=result, error=error,
                           plant_name=plant_name, season=season,
                           location=location, stage=stage,
                           plants=plants, recent=recent)

@app.route('/admin')
def admin():
    plants = get_all_plants_full()
    return render_template('admin.html', plants=plants)

@app.route('/admin/add', methods=['POST'])
def admin_add():
    f = request.form
    fields = ['name','season','location','benefits',
              'seedling_sun','seedling_water','seedling_fert',
              'veg_sun','veg_water','veg_fert',
              'flower_sun','flower_water','flower_fert']
    values = {k: f.get(k,'').strip() for k in fields}

    if not all(values.values()):
        flash("All fields are required!", "error")
    else:
        success = add_plant(
            values['name'], values['season'], values['location'], values['benefits'],
            values['seedling_sun'], values['seedling_water'], values['seedling_fert'],
            values['veg_sun'],      values['veg_water'],      values['veg_fert'],
            values['flower_sun'],   values['flower_water'],   values['flower_fert']
        )
        if success:
            flash(f"✅ '{values['name']}' added successfully!", "success")
        else:
            flash(f"⚠️ '{values['name']}' already exists.", "error")

    return redirect(url_for('admin'))

@app.route('/admin/delete/<int:plant_id>', methods=['POST'])
def admin_delete(plant_id):
    deleted_name = delete_plant(plant_id)
    if deleted_name:
        flash(f"🗑 '{deleted_name}' deleted successfully.", "success")
    else:
        flash("Plant not found.", "error")
    return redirect(url_for('admin'))

if __name__ == '__main__':
    app.run(host='0.0.0.0',port=5000)