The place that will bring together all parts of the project(Jump Coach) in one place .


the following instruction is for the person who is going to keep merging/tracking the project repos :

  < ----      for ML   ------ >

----> only one time use <----------

git remote add JumpCoach-ML https://github.com/1syedbil/JumpCoach-ML.git

----> only one time use <----------

git fetch JumpCoach-ML <br> </br>
git merge JumpCoach-ML/main --allow-unrelated-histories

****************************************************************************************

  < ----      for Front-end   ------ >
  
----> only one time use <----------

git remote add jumpcoach_app https://github.com/Flooo03/jumpcoach_app.git

----> only one time use <----------

git fetch jumpcoach_app <br> </br>
git merge jumpcoach_app/master --allow-unrelated-histories


********************************************************************************************

finishing touch-ups:


1. git commit -m "the message"

2. git push origin main




