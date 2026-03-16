<<<<<<< HEAD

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

git remote add jumpcoach_app https://github.com/AmandeepNath/JumpCoachApp.git

----> only one time use <----------

git fetch jumpcoach_app <br> </br>
git merge jumpcoach_app/master --allow-unrelated-histories


********************************************************************************************

finishing touch-ups:


1. git commit -m "the message"

2. git push origin main


=======
# Starter Template with React Navigation

This is a minimal starter template for React Native apps using Expo and React Navigation.

It includes the following:

- Example [Native Stack](https://reactnavigation.org/docs/native-stack-navigator) with a nested [Bottom Tab](https://reactnavigation.org/docs/bottom-tab-navigator)
- Web support with [React Native for Web](https://necolas.github.io/react-native-web/)
- TypeScript support and configured for React Navigation
- Automatic [deep link](https://reactnavigation.org/docs/deep-linking) and [URL handling configuration](https://reactnavigation.org/docs/configuring-links)
- Theme support [based on system appearance](https://reactnavigation.org/docs/themes/#using-the-operating-system-preferences)
- Expo [Development Build](https://docs.expo.dev/develop/development-builds/introduction/) with [Continuous Native Generation](https://docs.expo.dev/workflow/continuous-native-generation/)

## Getting Started

1. Create a new project using this template:

   ```sh
   npx create-expo-app@latest --template react-navigation/template
   ```

2. Edit the `app.json` file to configure the `name`, `slug`, `scheme` and bundle identifiers (`ios.bundleIdentifier` and `android.bundleIdentifier`) for your app.

3. Edit the `src/App.tsx` file to start working on your app.

## Running the app

- Install the dependencies:

  ```sh
  npm install
  ```

- Start the development server:

  ```sh
  npm start
  ```

- Build and run iOS and Android development builds:

  ```sh
  npm run ios
  # or
  npm run android
  ```

- In the terminal running the development server, press `i` to open the iOS simulator, `a` to open the Android device or emulator, or `w` to open the web browser.

## Notes

This project uses a [development build](https://docs.expo.dev/develop/development-builds/introduction/) and cannot be run with [Expo Go](https://expo.dev/go). To run the app with Expo Go, edit the `package.json` file, remove the `expo-dev-client` package and `--dev-client` flag from the `start` script.

We highly recommend using the development builds for normal development and testing.

The `ios` and `android` folder are gitignored in the project by default as they are automatically generated during the build process ([Continuous Native Generation](https://docs.expo.dev/workflow/continuous-native-generation/)). This means that you should not edit these folders directly and use [config plugins](https://docs.expo.dev/config-plugins/) instead. However, if you need to edit these folders, you can remove them from the `.gitignore` file so that they are tracked by git.

## Resources

- [React Navigation documentation](https://reactnavigation.org/)
- [Expo documentation](https://docs.expo.dev/)

---

Demo assets are from [lucide.dev](https://lucide.dev/)
=======
MAIN LIBRARIES

OpenCV     --- breaking down the uploaded optimal shooting form into frames <br>
MediaPipe  --- analyzes the frames, extracts the positions of the different joins <br>
NumPy      --- calculate angles of joint + stabilize/normalize the values of joint positions <br>
SciPy      --- calculate angles of joint + stabilize/normalize the values of joint positions <br>

*********************************************************************************************************************************************************

HOW TO SETUP PROJECT DIRECTORY:

*****YOU MUST INSTALL PYTHON 3.11.9 AND RUN ALL COMMANDS IN POWERSHELL INSIDE THE ROOT DIRECTORY*****

Step 1. Clone the repo


Step 2. Go to the root directory of the cloned project in PowerShell


Step 3. Setup and then run virtual environment

*create environment
Command: `py -3.11 -m venv .venv`

*start environment
Command: `.\.venv\Scripts\Activate.ps1`


Step 4. Setup pip

Command: `python -m pip install --upgrade pip setuptools wheel`


Step 5. Install all dependencies

Command: `pip install -e .`


Step 6. Verify setup succeeded. The following command will print "Ready" if it succeeds

Command: `python -c "import jumpcoach_ml; print('Ready')"`


Step 7. Always run/test the program in the virtual environment because that's where you install the dependencies.

Command: `.\.venv\Scripts\Activate.ps1`

**********************************************************************************************************************


<img width="543" height="700" alt="AnalyzeUploadedVidFlowChart" src="https://github.com/user-attachments/assets/0d9fca3b-73be-4335-916b-320782eeac0b" />



>>>>>>> JumpCoach-ML/main

