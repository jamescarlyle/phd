import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# Define the confusion matrix
cm = np.array([[0.23 0.03 0.08 0.02 0.04 0.06 0.1  0.03 0.34 0.07]
 [0.01 0.13 0.06 0.03 0.04 0.04 0.08 0.03 0.55 0.04]
 [0.04 0.04 0.11 0.05 0.07 0.08 0.12 0.05 0.38 0.07]
 [0.04 0.03 0.1  0.05 0.08 0.08 0.11 0.04 0.39 0.08]
 [0.03 0.03 0.1  0.04 0.07 0.07 0.11 0.05 0.41 0.1 ]
 [0.05 0.03 0.07 0.04 0.06 0.08 0.11 0.04 0.44 0.08]
 [0.05 0.02 0.09 0.04 0.06 0.06 0.14 0.04 0.41 0.1 ]
 [0.03 0.03 0.06 0.03 0.06 0.08 0.13 0.08 0.42 0.07]
 [0.03 0.06 0.1  0.04 0.07 0.06 0.11 0.05 0.37 0.11]
 [0.03 0.02 0.1  0.03 0.07 0.05 0.12 0.06 0.41 0.11]])

plt.figure(figsize=(10, 8))
sns.set_theme(style=white)

# Plot heatmap
ax = sns.heatmap(
    cm,
    annot=True,
    fmt".2f",
    cmap=Blues,
    cbar=True,
    xticklabels=[str(i) for i in range(10)],
    yticklabels=[str(i) for i in range(10)],
    linewidths=0.5,
    linecolor='lightgrey',
    square=True
)

plt.title(Normalized Confusion Matrix, fontsize=14, pad=15, fontweight='bold')
plt.xlabel(Predicted Label, fontsize=12, labelpad=10)
plt.ylabel(True Label, fontsize=12, labelpad=10)
plt.tight_layout()

# Save image
plt.savefig(confusion_matrix.png, dpi=300)
plt.close()
print(Confusion matrix generated and saved successfully.)
