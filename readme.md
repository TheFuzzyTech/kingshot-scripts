# Readme

## What this script does
This script takes in a CSV of reservation requests for Chief Minister and Noble advisor positions. For Chief Minister it calculates the point potential for each user based on TrueGold and Speedups and uses that to place a person in a time slot in their requested range of slots. If there are conflicting time slots the person with the highest point potential will win that slot. For Noble Advisor the priority goes to those training T11 Troops. Logging is included to show who wins a each slot and will notify you if someone does not receive a slot at all. The script will output json that can then be imported into the reservation planner on kingshot.net

## Getting Started
This Script uses a template from the reservation planner on kingshot.net. There is a sample template in this repo (template.json). This script also expects a csv file with the following headers for chief minister: `Name, Player ID Number, Speedup days, Truegold, Preferred Time` and the following headers for Noble Advisor: `Name, Player ID Number, Troop Level, Speedup days, Preferred Time`. The way I collected these was with a Google form that wrote the data to a Google Sheet. I then exported the Google Sheet as a CSV.

## Arguments
`--template` Required. An empty export from the kingshot.net appointment planner.

`--out` Required. The json file to output from the script to import into the kingshot.net appointment planner.

`--chief-csv` The csv file of player data to input to the script for chief minister.

`--noble-csv` The csv file of player data to input to the script for noble advisor.

`--log` Path to a file for generating logs.

## Sample Data
You can test this with sample data that is provided in the repo. An example that would generate only chief minister positions would be: `python3 reservations.py --template template.json --chief-csv day1.csv --out day1.json --log day1.txt`