# Until kapis is in Homebrew's own list, this file makes the repository a tap:
#   brew tap devcharuzu/kapis https://github.com/devCharuzu/kapis
#   brew install --cask kapis
cask "kapis" do
  version "0.1.0"
  sha256 :no_check

  url "https://github.com/devCharuzu/kapis/releases/download/v#{version}/Kapis-#{version}.dmg"
  name "kapis"
  desc "Illustrated frame around the active window"
  homepage "https://github.com/devCharuzu/kapis"

  depends_on macos: ">= :sonoma"

  app "Kapis.app"

  uninstall quit: "io.github.devcharuzu.kapis"

  zap trash: [
    "~/Library/Application Support/Kapis",
    "~/Library/Preferences/io.github.devcharuzu.kapis.plist",
  ]
end
