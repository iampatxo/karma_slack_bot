# Balandritos (aka Karma)

Balandritos is a Slack Bot that allows to give karma points to the user you choose using some commands. This will create a environment where everyone has balandritos/karma points, and the users will be able to see the ranking, and who is the one with more balandritos.

## Installation

No installation required (yet). You only need in your system Python & Docker.


## Usage
Set in the main folder and to the following
```python
docker-compose up -d 
```
```python
python3 src/karmabot/main.py 
```

Later you will need to go to the slack sandbox and start testing the Karma Bot. You need to add @Karma to your channel if you are doing it in a channel. Later you need to mention @Karma and add a command.


* **give_karma**: To give Karma to someone, you have to mention them
```
@Karma give_karma to @patxo.torre
```
* **my_karma**: Reply you, using DM, which is you karma
```
/karma me
```
* **my_team_karma**: Reply you in the thread which is your team Karma (a team is when you share managers). Ranked.
```
/karma my_team
```
* **my_managed_karma**:  Reply you, using DM, which is the karma for the team you are the manager. Ranked.
```
/karma my_managed
```

## Things Pending


## Contributing

Pull requests are welcome. For major changes, please open an issue first
to discuss what you would like to change.

Please make sure to update tests as appropriate.
