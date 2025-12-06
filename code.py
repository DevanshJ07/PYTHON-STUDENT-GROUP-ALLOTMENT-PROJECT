import statistics
import math
import matplotlib.pyplot as plt
import os

# STEP 1 — Read and Group Data

def read_n_group_file(filename):
    students = []
    with open(filename, 'r') as file:
        header_line = file.readline().strip()
        for line in file:
            line = line.strip()
            fields = line.split(',')
            if len(fields) == 6:
                student = {
                    'Tutorial Group': fields[0],
                    'Student ID': fields[1],
                    'School': fields[2],
                    'Name': fields[3],
                    'Gender': fields[4],
                    'CGPA': float(fields[5])
                }
                students.append(student)
    return students


def create_tutgrps(students):
    tutgroups = {}
    for student in students:
        group = student['Tutorial Group']
        tutgroups.setdefault(group, []).append(student)
    return tutgroups


students = read_n_group_file("records.csv")
tutgroups = create_tutgrps(students)
for eachGrp in tutgroups:
    for student in tutgroups[eachGrp]:
        student.pop('Tutorial Group', None)

# =========================
# STEP 2 — College Membership Helper
# =========================
def collegeMembership(team):
    schDict = {
        "CoE": ["CCED", "CEE", "EEE", "MSE", "MAE"],
        "HASS": ["ADM", "SoH", "SSS", "WKWSCI"]
    }
    coe = hass = 0
    for s in team:
        school = s['School']
        if school in schDict["CoE"] or school.lower() == "coe":
            coe += 1
        if school in schDict["HASS"] or school.lower() == "hass":
            hass += 1
    return coe, hass


# STEP 3 — CGPA Categorization & Gender Ratio

def categoriesGPA(group_name):
    tutgroups[group_name] = sorted(tutgroups[group_name],
                                   key=lambda x: x['CGPA'], reverse=True)
    high, medium, low = [], [], []
    n = len(tutgroups[group_name])
    upper = math.floor(n * 0.25)
    lower = math.floor(n * 0.75)
    highGPA = tutgroups[group_name][upper]['CGPA']
    lowGPA = tutgroups[group_name][lower]['CGPA']
    for st in tutgroups[group_name]:
        if st['CGPA'] >= highGPA:
            high.append(st)
        elif st['CGPA'] > lowGPA:
            medium.append(st)
        else:
            low.append(st)
    return high, medium, low


def genderRation(group_name):
    male = sum(1 for s in tutgroups[group_name]
               if s['Gender'].lower() == 'male')
    return male / len(tutgroups[group_name])

# STEP 4 — Team Formation

def formTeam(group_name, avg_cgpa, gender_contraint):
    high, medium, low = categoriesGPA(group_name)
    cgpa_tolerance = 0.15
    copyGroup = tutgroups[group_name].copy()
    teams, team_no = [], 1
    school_contraint = True
    allow_gpa_tolerance = True

    def removeByID(LIST, st):
        sid = st["Student ID"]
        return [s for s in LIST if s["Student ID"] != sid]

    def remove_student_from_all(st):
        nonlocal high, medium, low, copyGroup
        high = removeByID(high, st)
        medium = removeByID(medium, st)
        low = removeByID(low, st)
        copyGroup = removeByID(copyGroup, st)

    def findBestCandidate(LIST, current, g_cons, s_cons, gpa_cons):
        best = None
        best_score = float("inf")
        for cand in LIST:
            tmp = current + [cand]
            avg_tmp = statistics.mean(s["CGPA"] for s in tmp)
            gpa_diff = abs(float(avg_cgpa) - avg_tmp)
            if gpa_cons and gpa_diff > cgpa_tolerance:
                continue
            if s_cons:
                schools = [s['School'] for s in current]
                if schools.count(cand['School']) >= 2:
                    continue
                coe, hass = collegeMembership(tmp)
                if coe >= 2 or hass >= 2:
                    continue
            if g_cons:
                genders = [s['Gender'] for s in current]
                if genders.count(cand['Gender']) >= 3:
                    continue
            sc_count, g_count = {}, {}
            for s in tmp:
                sc = s['School'].lower()
                gn = s['Gender'].lower()
                sc_count[sc] = sc_count.get(sc, 0) + 1
                g_count[gn] = g_count.get(gn, 0) + 1
            maj_sc = max(sc_count.values()) if sc_count else 0
            maj_g = max(g_count.values()) if g_count else 0
            sc_pen = max(0, maj_sc - 2.5)
            g_pen = max(0, maj_g - 2.5)
            score = 3 * gpa_diff + 2 * sc_pen + g_pen
            if score < best_score:
                best_score = score
                best = cand
        return best

    while copyGroup:
        team = []
        if high:
            h = high.pop(0)
            team.append(h)
            remove_student_from_all(h)
        if low:
            l = low.pop(0)
            team.append(l)
            remove_student_from_all(l)
        while len(team) < 5 and medium:
            cand = findBestCandidate(medium, team, gender_contraint,
                                     school_contraint, allow_gpa_tolerance)
            if cand:
                team.append(cand)
                remove_student_from_all(cand)
            else:
                break
        if len(team) < 5 and (high or low):
            comb = high + low
            while len(team) < 5 and comb:
                cand = findBestCandidate(comb, team, gender_contraint,
                                         school_contraint, allow_gpa_tolerance)
                if cand:
                    team.append(cand)
                    remove_student_from_all(cand)
                    comb = high + low
                else:
                    break
        while len(team) < 5 and copyGroup:
            cand = findBestCandidate(copyGroup, team, gender_contraint,
                                     school_contraint, allow_gpa_tolerance)
            if cand:
                team.append(cand)
                remove_student_from_all(cand)
                continue
            if gender_contraint:
                gender_contraint = False
                continue
            if school_contraint:
                school_contraint = False
                continue
            allow_gpa_tolerance = False
            if not cand and copyGroup:
                team.append(copyGroup.pop(0))
        for m in team:
            m["Team Assigned"] = f"Team {team_no}"
        teams.append(team)
        team_no += 1
    return teams

# STEP 6 — Evaluation & Output

avg_cgpa = statistics.mean(s["CGPA"] for s in students)
avg_cgpa = format(avg_cgpa, ".2f")
outPut = []

for group_name, group_student in tutgroups.items():
    ratio = genderRation(group_name)
    constraint = not (ratio >= 0.6 or ratio <= 0.4)
    teams = formTeam(group_name, avg_cgpa, constraint)
    for team in teams:
        for member in team:
            outPut.append({
                "Tutorial Group": group_name,
                "Student ID": member["Student ID"],
                "School": member["School"],
                "Name": member["Name"],
                "Gender": member["Gender"],
                "CGPA": member["CGPA"],
                "Team Assigned": member["Team Assigned"]
            })

with open("Final_Team_Assignment.csv", "w") as f:
    header = outPut[0].keys()
    f.write(",".join(header) + "\n")
    for s in outPut:
        vals = [str(s[h]) for h in header]
        f.write(",".join(vals) + "\n")
print(" Output saved to Final_Team_Assignment.csv")

# =========================
# STEP 7 — Visualization
# =========================
os.makedirs("Group_Graphs", exist_ok=True)

# --- Save group-wise plots automatically ---
for group_name in tutgroups:
    group_path = os.path.join("Group_Graphs", group_name)
    os.makedirs(group_path, exist_ok=True)

    teams = formTeam(group_name, avg_cgpa, True)
    team_names = [f"Team {i+1}" for i in range(len(teams))]
    team_avg_cgpa = [statistics.mean(s["CGPA"] for s in t) for t in teams]
    team_gender = [(sum(1 for s in t if s["Gender"].lower()=="male"),
                    sum(1 for s in t if s["Gender"].lower()=="female")) for t in teams]
    team_school = [len(set(s["School"] for s in t)) for t in teams]

    # CGPA Dot Plot
    plt.figure(figsize=(8,4))
    plt.plot(team_names, team_avg_cgpa, 'o', color='royalblue')
    plt.title(f"{group_name} - Team CGPA Balance")
    plt.xlabel("Teams"); plt.ylabel("Average CGPA")
    plt.xticks(rotation=45); plt.grid(True, linestyle='--', alpha=0.4)
    plt.tight_layout()
    plt.savefig(os.path.join(group_path, f"{group_name}_CGPA_DotPlot.png"))
    plt.close()

    #  Gender Distribution
    males = [g[0] for g in team_gender]; females = [g[1] for g in team_gender]
    x = range(len(team_names))
    plt.figure(figsize=(8,4))
    plt.bar(x, males, label="Male")
    plt.bar(x, females, bottom=males, label="Female")
    plt.title(f"{group_name} - Gender Distribution")
    plt.xlabel("Teams"); plt.ylabel("Count")
    plt.xticks(x, team_names, rotation=45); plt.legend(); plt.tight_layout()
    plt.savefig(os.path.join(group_path, f"{group_name}_Gender_Bar.png"))
    plt.close()

    #  School Diversity
    plt.figure(figsize=(8,4))
    plt.bar(team_names, team_school, color="seagreen")
    plt.title(f"{group_name} - School Diversity")
    plt.xlabel("Teams"); plt.ylabel("Unique Schools per Team")
    plt.xticks(rotation=45); plt.tight_layout()
    plt.savefig(os.path.join(group_path, f"{group_name}_School_Bar.png"))
    plt.close()

print(" Individual group graphs saved inside 'Group_Graphs' folder.")

# --- User Interactive Visualization ---
# #  STEP 7:  GROUP VISUALIZATION ACCORDING TO THE USER
# #  GROUP VISUALIZATION ACCORDING TO THE USER
grouped_teams = {}
for student in outPut:
    group = student["Tutorial Group"]
    team = student["Team Assigned"]
    if group not in grouped_teams:
        grouped_teams[group] = {}
    if team not in grouped_teams[group]:
        grouped_teams[group][team] = []
    grouped_teams[group][team].append(student)

# User interactive section for visualization
while True:
    show_graph = input("\nDo you want to view graphs for a specific tutorial group? (yes/no): ").strip().lower()
    if show_graph == "no":
        break
    elif show_graph == "yes":
        group_name = input("Enter the Tutorial Group (e.g., G-1): ").strip()
        if group_name not in grouped_teams:
            print(" Invalid group name.  try again.")
            continue
        teams = grouped_teams[group_name]
        team_names = list(teams.keys())
        team_avg_cgpa = [statistics.mean(s["CGPA"] for s in teams[t]) for t in team_names]
        team_gender = [
            (sum(1 for s in teams[t] if s["Gender"].lower() == "male"),
             sum(1 for s in teams[t] if s["Gender"].lower() == "female"))
            for t in team_names
        ]
        team_school = [len(set(s["School"] for s in teams[t])) for t in team_names]

        # Dot Plot: Average CGPA
        plt.figure(figsize=(8, 4))
        plt.plot(team_names, team_avg_cgpa, marker='o', linestyle='', color='royalblue', markersize=6)
        plt.title(f"{group_name} - Team CGPA Balance")
        plt.xlabel("Teams")
        plt.ylabel("Average CGPA")
        plt.xticks(rotation=45)
        plt.grid(True, linestyle='--', alpha=0.4)
        plt.tight_layout()
        plt.show()

        #Bar Chart: Gender Distribution
        males = [g[0] for g in team_gender]
        females = [g[1] for g in team_gender]
        x = range(len(team_names))
        plt.figure(figsize=(8, 4))
        plt.bar(x, males, label="Male")
        plt.bar(x, females, bottom=males, label="Female")
        plt.title(f"{group_name} - Gender Distribution")
        plt.xlabel("Teams")
        plt.ylabel("Count")
        plt.xticks(x, team_names, rotation=45)
        plt.legend()
        plt.tight_layout()
        plt.show()

        # Bar Chart: School Diversity
        plt.figure(figsize=(8, 4))
        plt.bar(team_names, team_school, color="seagreen")
        plt.title(f"{group_name} - School Diversity")
        plt.xlabel("Teams")
        plt.ylabel("Unique Schools per Team")
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.show()
    else:
        print("Please enter 'yes' or 'no' ")

# --- Overall Analysis ---
overall_path = "Overall_Analysis_of_Team_Distribution"
os.makedirs(overall_path, exist_ok=True)

all_team_cgpa = [float(s["CGPA"]) for s in outPut]
plt.figure(figsize=(10,4))
plt.plot(range(len(all_team_cgpa)), all_team_cgpa, 'o', color='royalblue')
plt.title("Overall Average CGPA of All Teams"); plt.ylabel("Average CGPA")
plt.grid(True, linestyle='--', alpha=0.4); plt.tight_layout()
plt.savefig(os.path.join(overall_path, "Overall_CGPA_DotPlot.png"))
plt.close()

mixed_school = same_school = 0
for g in tutgroups:
    teams = formTeam(g, avg_cgpa, True)
    for t in teams:
        schools = [s["School"] for s in t]
        if len(set(schools)) > 1: mixed_school += 1
        else: same_school += 1
plt.figure(figsize=(5,4))
plt.bar(["Mixed Schools","Same School"], [mixed_school, same_school],
        color=["mediumseagreen","salmon"])
plt.title("Team Distribution by School Diversity")
plt.ylabel("Number of Teams"); plt.tight_layout()
plt.savefig(os.path.join(overall_path, "School_Diversity_Bar.png"))
plt.close()

mixed_gender = same_gender = 0
for g in tutgroups:
    teams = formTeam(g, avg_cgpa, True)
    for t in teams:
        genders = [s["Gender"] for s in t]
        if len(set(genders)) > 1: mixed_gender += 1
        else: same_gender += 1
plt.figure(figsize=(5,4))
plt.bar(["Mixed Gender","Same Gender"], [mixed_gender, same_gender],
        color=["skyblue","lightcoral"])
plt.title("Team Distribution by Gender Diversity")
plt.ylabel("Number of Teams"); plt.tight_layout()
plt.savefig(os.path.join(overall_path, "Gender_Diversity_Bar.png"))
plt.close()

print(" Overall analysis graphs saved in 'Overall_Analysis_of_Team_Distribution' folder.")

